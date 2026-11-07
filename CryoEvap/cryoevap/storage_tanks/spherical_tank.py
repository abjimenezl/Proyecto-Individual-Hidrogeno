"""
Isobaric evaporation of a pure cryogen in a SPHERICAL storage tank (1-D model).

Extension of the CryoEvap vertical-cylinder model (Huerta & Vesovic) to spherical
geometry, following the formulation of Burton (Imperial College, 2023) but written
in conservative finite-volume form so that mass and energy balances close exactly
up to time-integration error.

Model assumptions (same philosophy as CryoEvap):
  * Liquid is well mixed and at saturation at the (constant) tank pressure.
  * Vapour temperature varies only with height z (radially uniform).
  * Vapour moves upwards in plug flow; its mass flow rate is uniform in z
    (pseudo-steady vapour mass balance), m_dot = B_L * (1 - rho_V,sat / rho_L).
  * Heat ingress through the wall follows Q = U A_o (T_air - T); a fraction eta_w
    of the heat entering through the vapour-wetted wall is conducted along the
    wall directly to the vapour-liquid interface (wall heat partitioning).
  * BOG leaves at the top of the sphere at the local vapour temperature.

Geometry (z measured upwards from the bottom of the inner sphere, radius R):
  cross-section        A(z)   = pi (2 R z - z^2)
  liquid volume        V_L(h) = pi h^2 (R - h/3)
  wall area per dz     w      = 2 pi R_o^2 / R      (outer surface, zone of the
                                                     same solid angle as dz)
  so A_L,o = w h and A_V,o = w (2R - h).

Vapour energy balance for node i (control volume V_i, faces i +/- 1/2):
  rho cp V_i dT_i/dt = (kA)_{i+1/2}(T_{i+1}-T_i)/dz - (kA)_{i-1/2}(T_i-T_{i-1})/dz
                       - m_dot cp (T_i - T_{i-1})               (upwind advection)
                       + (1-eta_w) U_V w dz_i (T_air - T_i)     (wall heating)
The dimensionless grid zeta = (z-h)/(2R-h) moves with the interface, which adds
the term (1-zeta) dh/dt dT/dz to dT/dt at fixed zeta.
"""
import numpy as np
import CoolProp.CoolProp as CP
from scipy.integrate import solve_ivp, cumulative_trapezoid
from scipy.optimize import brentq

from ..cryogens.cryogen import Cryogen


class SphericalTank:
    """Container for the isobaric evaporation of a pure cryogen in a sphere."""

    def __init__(self, d_i, d_o, LF=0.95):
        self.d_i = d_i                      # Internal diameter / m
        self.d_o = d_o                      # External diameter / m
        self.R = d_i / 2                    # Internal radius / m
        self.R_o = d_o / 2                  # External radius / m
        self.V = 4.0 / 3.0 * np.pi * self.R ** 3   # Internal volume / m3
        self.LF = LF                        # Initial liquid filling / -
        self.cryogen = Cryogen()

        # Outer wall area per unit inner height (constant for a sphere) / m
        self.w = 2 * np.pi * self.R_o ** 2 / self.R

        # Simulation control
        self.z_grid = np.linspace(0, 1, 60)   # dimensionless vapour grid
        self.time_interval = 600              # s, recording interval
        self.method = 'LSODA'
        self.rtol = 1e-7
        self.atol = 1e-7

        self.sol = None
        self.data = {}

    @classmethod
    def from_volume(cls, V, insulation_thickness, LF=0.95):
        """Build a sphere from its internal volume (m3) and insulation thickness (m)."""
        d_i = 2 * (3 * V / (4 * np.pi)) ** (1 / 3)
        return cls(d_i, d_i + 2 * insulation_thickness, LF)

    # ------------------------------------------------------------------ #
    # Heat transfer properties
    # ------------------------------------------------------------------ #
    def set_HeatTransProps(self, U_L, U_V, T_air, eta_w=0.0, Q_extra=0.0):
        """
        U_L, U_V : overall heat transfer coefficients (outer area) / W m-2 K-1
        T_air    : ambient temperature / K
        eta_w    : wall heat partitioning fraction / -
        Q_extra  : additional constant heat leak to the liquid (supports,
                   piping) / W
        """
        self.U_L = U_L
        self.U_V = U_V
        self.T_air = T_air
        self.eta_w = eta_w
        self.Q_extra = Q_extra

    # ------------------------------------------------------------------ #
    # Geometry
    # ------------------------------------------------------------------ #
    def V_L_of_h(self, h):
        return np.pi * h ** 2 * (self.R - h / 3.0)

    def h_of_V_L(self, V_L):
        """Liquid height from liquid volume (monotonic cubic, root in [0, 2R])."""
        V_L = min(max(V_L, 0.0), self.V)
        if V_L <= 0:
            return 0.0
        if V_L >= self.V:
            return 2 * self.R
        return brentq(lambda h: self.V_L_of_h(h) - V_L, 0.0, 2 * self.R,
                      xtol=1e-12 * self.R)

    def area(self, z):
        """Horizontal cross-section at height z / m2."""
        z = np.clip(z, 0.0, 2 * self.R)
        return np.pi * np.clip(2 * self.R * z - z ** 2, 0.0, None)

    def zone_volume(self, za, zb):
        """Volume of the spherical zone between heights za < zb / m3."""
        F = lambda z: np.pi * (self.R * z ** 2 - z ** 3 / 3.0)
        return F(zb) - F(za)

    def _cells(self, h):
        """Node heights, cell boundaries, cell volumes and lengths for interface h."""
        L_V = 2 * self.R - h
        z = h + self.z_grid * L_V
        dz = L_V * (self.z_grid[1] - self.z_grid[0])
        zb = np.empty(len(z) + 1)
        zb[0] = h
        zb[-1] = 2 * self.R
        zb[1:-1] = 0.5 * (z[1:] + z[:-1])
        V_cell = self.zone_volume(zb[:-1], zb[1:])
        l_cell = zb[1:] - zb[:-1]
        return z, zb, V_cell, l_cell, dz

    @property
    def A_L(self):
        """Outer wall area wetted by liquid at the initial filling / m2"""
        return self.w * self.h_of_V_L(self.V * self.LF)

    # ------------------------------------------------------------------ #
    # Properties
    # ------------------------------------------------------------------ #
    def _props(self, T):
        """Local vapour density, cp, k and enthalpy at the tank pressure."""
        Ts = np.array(T, dtype=float).copy()
        Ts = np.maximum(Ts, self.cryogen.T_sat + 1e-3)   # avoid two-phase call
        P = self.cryogen.P
        fl = self.cryogen.name
        rho = CP.PropsSI('D', 'P', P, 'T', Ts, fl)
        cp = CP.PropsSI('C', 'P', P, 'T', Ts, fl)
        k = CP.PropsSI('L', 'P', P, 'T', Ts, fl)
        return rho, cp, k

    def _enthalpy(self, T):
        Ts = np.maximum(np.array(T, dtype=float), self.cryogen.T_sat + 1e-3)
        return CP.PropsSI('H', 'P', self.cryogen.P, 'T', Ts, self.cryogen.name)

    # ------------------------------------------------------------------ #
    # Heat flows for a given state
    # ------------------------------------------------------------------ #
    def _heat_flows(self, V_L, T):
        c = self.cryogen
        h = self.h_of_V_L(V_L)
        z, zb, V_cell, l_cell, dz = self._cells(h)

        # Wall heat entering each vapour cell (outer area w * l_cell)
        Q_wall = self.U_V * self.w * l_cell * (self.T_air - T)
        # Node 0 sits at T_sat on the interface: its wall heat goes to the liquid
        Q_wall_0 = Q_wall[0]
        Q_wall_v = Q_wall.copy()
        Q_wall_v[0] = 0.0

        Q_L_in = self.U_L * self.w * h * (self.T_air - c.T_sat)
        Q_wi = self.eta_w * Q_wall_v.sum()
        rho, cp, k = self._props(T)
        A_T = self.area(h)
        dTdz_i = (-3 * T[0] + 4 * T[1] - T[2]) / (2 * dz)
        Q_VL = k[0] * A_T * dTdz_i
        Q_L_tot = Q_L_in + Q_wall_0 + Q_wi + Q_VL + self.Q_extra
        return dict(h=h, z=z, zb=zb, V_cell=V_cell, l_cell=l_cell, dz=dz,
                    Q_wall_v=Q_wall_v, Q_wall_0=Q_wall_0, Q_L_in=Q_L_in,
                    Q_wi=Q_wi, Q_VL=Q_VL, Q_L_tot=Q_L_tot, rho=rho, cp=cp, k=k,
                    A_T=A_T)

    # ------------------------------------------------------------------ #
    # ODE system
    # ------------------------------------------------------------------ #
    def _rhs(self, t, y):
        c = self.cryogen
        V_L = y[0]
        T = y[1:].copy()
        T[0] = c.T_sat

        f = self._heat_flows(V_L, T)
        dH_LV = c.h_V - c.h_L
        B_L = f['Q_L_tot'] / dH_LV                      # kg/s evaporated
        dV_L = -B_L / c.rho_L
        m_dot = B_L * (1.0 - c.rho_V_sat / c.rho_L)     # net vapour flow upwards

        z, zb, V_cell, dz = f['z'], f['zb'], f['V_cell'], f['dz']
        rho, cp, k = f['rho'], f['cp'], f['k']
        n = len(T)

        # Conductive fluxes at internal faces (between node i and i+1)
        A_face = self.area(zb[1:-1])
        k_face = 0.5 * (k[1:] + k[:-1])
        q_cond = k_face * A_face * (T[1:] - T[:-1]) / dz   # W, upward-negative

        dT = np.zeros(n)
        # interior and top nodes i = 1..n-1
        net = np.zeros(n)
        net[1:] += -q_cond                    # from below (face i-1/2)
        net[1:-1] += q_cond[1:]               # from above (face i+1/2)
        net[1:] += -m_dot * cp[1:] * (T[1:] - T[:-1])
        net[1:] += (1.0 - self.eta_w) * f['Q_wall_v'][1:]
        dT[1:] = net[1:] / (rho[1:] * cp[1:] * V_cell[1:])

        # Moving grid correction at fixed zeta: dT/dt|zeta = dT/dt|z + (1-zeta) dh/dt dT/dz
        dhdt = dV_L / max(f['A_T'], 1e-12)
        dTdz = np.zeros(n)
        dTdz[1:] = (T[1:] - T[:-1]) / dz
        dT[1:] += (1.0 - self.z_grid[1:]) * dhdt * dTdz[1:]
        dT[0] = 0.0
        return np.concatenate(([dV_L], dT))

    # ------------------------------------------------------------------ #
    # Driver
    # ------------------------------------------------------------------ #
    def evaporate(self, t_f):
        c = self.cryogen
        VL_0 = self.V * self.LF
        T0 = np.full(len(self.z_grid), c.T_sat)
        y0 = np.concatenate(([VL_0], T0))
        t_eval = np.arange(0, t_f + 1e-9, self.time_interval)
        self.sol = solve_ivp(self._rhs, (0, t_f), y0, t_eval=t_eval,
                             method=self.method, rtol=self.rtol, atol=self.atol)
        if not self.sol.success:
            raise RuntimeError(self.sol.message)
        self._reconstruct()
        return self.sol

    def _reconstruct(self):
        c = self.cryogen
        t = self.sol.t
        keys = ['h', 'Q_L_in', 'Q_V', 'Q_wi', 'Q_VL', 'Q_wall_0', 'Q_tot', 'B_L',
                'm_V', 'H_V', 'T_BOG', 'Tv_avg']
        d = {k: np.zeros(len(t)) for k in keys}
        for j in range(len(t)):
            V_L = self.sol.y[0, j]
            T = self.sol.y[1:, j].copy()
            T[0] = c.T_sat
            f = self._heat_flows(V_L, T)
            d['h'][j] = f['h']
            d['Q_L_in'][j] = f['Q_L_in']
            d['Q_V'][j] = f['Q_wall_v'].sum()
            d['Q_wi'][j] = f['Q_wi']
            d['Q_VL'][j] = f['Q_VL']
            d['Q_wall_0'][j] = f['Q_wall_0']
            d['Q_tot'][j] = f['Q_L_in'] + f['Q_wall_v'].sum() + f['Q_wall_0'] + self.Q_extra
            d['B_L'][j] = f['Q_L_tot'] / (c.h_V - c.h_L)
            rho = f['rho']
            rho[0] = c.rho_V_sat
            hV = self._enthalpy(T)
            hV[0] = c.h_V
            d['m_V'][j] = np.sum(rho * f['V_cell'])
            d['H_V'][j] = np.sum(rho * hV * f['V_cell'])
            d['T_BOG'][j] = T[-1]
            d['Tv_avg'][j] = np.sum(rho * T * f['V_cell']) / d['m_V'][j]

        d['Time'] = t
        d['V_L'] = self.sol.y[0]
        d['m_L'] = c.rho_L * d['V_L']
        # BOG from the vapour mass balance: BOG = B_L - dm_V/dt
        dmV = np.gradient(d['m_V'], t, edge_order=2) if len(t) > 2 else np.zeros(len(t))
        d['BOG'] = d['B_L'] - dmV
        d['h_BOG'] = self._enthalpy(d['T_BOG'])
        d['BOR_day'] = d['BOG'] * 86400 / d['m_L']      # fraction of liquid per day
        self.data = d

    # ------------------------------------------------------------------ #
    # Conservation checks
    # ------------------------------------------------------------------ #
    def balance_check(self):
        """Relative closure of the global mass and energy balances at t_f.

        Mass:   m_L0 + m_V0 = m_L + m_V + int BOG dt
        Energy (isobaric): int Q dt = Delta(m_L h_L + H_V) + int BOG h_BOG dt
        Errors are normalised by the integrated quantity crossing the boundary.
        """
        d = self.data
        c = self.cryogen
        t = d['Time']
        out_m = cumulative_trapezoid(d['BOG'], t, initial=0)
        m_tot = d['m_L'] + d['m_V']
        err_m = (m_tot[0] - m_tot[-1] - out_m[-1]) / out_m[-1]

        E_in = cumulative_trapezoid(d['Q_tot'], t, initial=0)
        E_out = cumulative_trapezoid(d['BOG'] * d['h_BOG'], t, initial=0)
        H_tank = d['m_L'] * c.h_L + d['H_V']
        dH = H_tank[-1] - H_tank[0]
        err_E = (E_in[-1] - dH - E_out[-1]) / E_in[-1]
        return {'mass_rel_error': err_m, 'energy_rel_error': err_E}

    def steady_state_BOG(self, window=6 * 3600):
        """Mean BOG (kg/s) and its relative drift over the last `window` seconds."""
        d = self.data
        t = d['Time']
        mask = t >= t[-1] - window
        bog = d['BOG'][mask]
        drift = (bog[-1] - bog[0]) / bog.mean()
        return bog.mean(), drift
