# Modelo, métodos numéricos y resultados

## Contenido

1. [Modelo físico](#1-modelo-físico)
2. [Esquema físico y nomenclatura](#2-esquema-físico-y-nomenclatura)
3. [Modelo matemático](#3-modelo-matemático)
4. [Modelo técnico-económico](#4-modelo-técnico-económico)
5. [Métodos numéricos](#5-métodos-numéricos)
6. [Resultados](#6-resultados)
7. [Conclusiones, limitaciones y trabajo futuro](#7-conclusiones-limitaciones-y-trabajo-futuro)
8. [Referencias](#8-referencias)

## 1. Modelo físico

### 1.1 Sistema

Se considera una esfera de radio interno R con una aislación t, a partir de esto se tiene R_o = R + t [3][4]. Con respecto al líquido saturado este va del fondo hasta una altura h, por otro lado, el vapor sobre este llega hasta 2R [4], considerando P = 1 atm con un venteo continuo por la válvula ubicada en la parte superior [5][8], se tienen como productos (LH₂ a 20,4 K, NH₃ a 239,8 K)[1][15]. Finalmente se considero puerto de Magallanes con una temperatura de 7°C y Quintero con 13°C, se tomo como temperatura media anual aproximada [D6].

### 1.2 Fenómenos considerados
- Entrada de calor al líquido (Q_L,in) y al vapor por la pared (Q_V, in) [5][8].
- Fracción de calor que entra por la pared en contacto con el vapor y que baja por la pared metálica hasta la interfase (η_w a la interfaz, 1 − η_w al vapor) [4][5].
- Calentamiento y estratificación del vapor [4][8][11][12].
- Conducción vapor hacía el líquido (Q_VL) y evaporación de este (B_L)[5][10].
- Flujo ascendente del vapor y posterior salida del BOG por la válvula, junto con el descenso de la interfaz [5][8].

### 1.3 Supuestos

| # | Supuesto | Justificación | Referencia |
| S1 | Operación isobárica (P constante) | Presión a 1 atm, ya que la válvula ventea o se relicua el gas evaporado, evitando aumentos de presión, esto permite que T_sat también sea constante | [3], [5], [8] |
| S2 | Líquido bien mezclado y saturado a T_sat(P) | Líquido está a la misma temperatura (T_sat a 1 atm). No se resuelve un perfil de temperatura en el líquido | [5], [11], [12] |
| S3 | Temperatura del vapor solo función de z | Para cada altura la temperatura del vapor es la misma (no varía en el radio). El vapor está más caliente arriba que abajo, está estratificado. | [5], [10], [11] |
| S4 | Vapor en flujo pistón con flujo másico uniforme | Vapor sube desde la interfaz hasta la válvula y el flujo másico es el mismo a cualquier altura. No se resuelven las recirculaciones por convección natural. | [5], [8] |
| S5 | Reparto del calor de pared, η_w = 0,7 | Calor que entra por la pared del vapor, el 70 % baja por conducción a través del metal hasta la interfaz y evapora líquido, el resto calienta el vapor. Este el valor que usa Burton (2024) en su modelo esférico | [4], [9], [11] |
| S6 | Coeficiente global U constante (conducción radial en cáscara esférica) | Calor que entra se calcula como Q = U·A·(T_aire − T). U viene de la conducción a través de un cascarón esférico de aislación con conductividad efectiva k_eff y esta no cambia en el tiempo ni con la altura. | [1], [2], [14] |
| S7 | Sin pérdidas fijas por soportes y cañerías (Q_extra = 0) | No se considera calor adicional por soportes estructurales, líneas de llenado o venteo. | [2], sección 6.4|
| S8 | T_air constante (media anual), sin radiación solar | T_aire = 7 °C en Magallanes y 13 °C en Quintero, todo el año y sin ciclo día–noche ni sol. | Promedio de temperaturas |
| S9 | Estado estacionario, sin carga ni descarga | Se compara el BOG con el sistema estabilizado, estanque quieto, sin llenado ni vaciado. | [3], [11] |
| S10 | Propiedades de CoolProp; hidrógeno normal (no para-H₂) | Densidades, calores específicos, conductividades y entalpías se calculan con CoolProp a la temperatura local y a 1 atm. El hidrógeno se modela como hidrógeno "normal" (75 % orto, 25 % para). | CoolProp |

## 2. Esquema físico y nomenclatura

![Esquema del estanque esférico isobárico](analisis_bog/figuras/diagrama_esfera.png)

*Uso de IA en el esquema:* Esquema de elaboración propia (mismo utilizado en la CR2), coloreado por Claude Opus 5.5.

### Nomenclatura

| Símbolo | Descripción | Unidad |
| R, R_o, t | Radio interno; externo; espesor aislación | m |
| z, h | altura esfera; altura interfaz L-V | m |
| A(z) | área horizontal a altura z | m² |
| V, V_L, LF | Volumen interno; líquido; fracción de llenado | m³, m³, – |
| T_air, T_sat, T_V(z), T_BOG | Temperatura ambiente; saturación; vapor a altura z; gas de salida | K |
| U_L, U_V, k_eff | Coeficiente global de transferencia de calor líquido; vapor; conductividad térmica efectiva de la aislación | W m⁻² K⁻¹, W m⁻¹ K⁻¹ |
| η_w | Fracción del calor que entra por la pared del vapor y que baja conducido por la pared hasta la interfazS | – |
| Q_L,in, Q_V, Q_wi, Q_VL, Q_extra, Q_L,tot | Calor que entra al líquido; vapor; parte de Q_V que llega a la interfaz; calor del vapor caliente al líquido a través de la interfaz (Ley de Fourier); pérdidas fijas por soportes y cañerías; calor total que recibe el líquido | W |
| B_L, ṁ, BOG | Tasa de evaporación líquido; flujo másico de vapor; flujo de gas que sale por la válvula | kg s⁻¹ |
| v(z) | Velocidad vapor a la altura z | m s⁻¹ |
| ρ_L, ρ_V, c_p,V, k_V, h_L, h_V | Densidad del líquido saturado; densidad del vapor; calor específico del vapor a presión constante; conductividad térmica del vapor; entalpías específicas del líquido y del vapor saturados| kg m⁻³, J kg⁻¹ K⁻¹, W m⁻¹ K⁻¹, J kg⁻¹ |
| BOR | Fracción de la masa de líquido que se evapora por día | % d⁻¹ |

## 3. Modelo matemático

### 3.1 Geometría de la esfera
Área de la sección horizontal, A(z).
Si se corta la esfera con un plano horizontal a la altura z, el corte es un círculo.
$A(z)=\pi\,(2Rz-z^2)\qquad$
A(z) = 0  en el fondo y en el techo, por otro lado, en la mitad z = R. Esta es la diferencia clave con el cilindro, donde es constante. La conducción y el flujo del vapor pasan por áreas que cambian con la altura, por eso la ecuación de energía del vapor considera A(z) dentro de la derivada.

El volumen del líquido, es la suma de todas las secciones desde el fondo hasta h (usa fórmula cascarón esférico).
$V_L(h)=\pi h^2\left(R-\tfrac{h}{3}\right)\qquad$ 
En el modelo se conoce V_L y se necesita h. Como V_L(h) es una ecuación cúbica en h, esta se consigue númericamente.

Área de pared por unidad de altura, w.
Por propiedad geométrica de la esfera tenemos que el área de un anillo de su superficie, entre dos planos horizontales, depende solo de la distancia entre los planos y no de dónde está el anillo. Al U estar referido al área exterior (radio R_o). Un anillo interior de altura dz corresponde a un anillo exterior de altura dz·R_o/R. Por ende el área es:
$w=\frac{2\pi R_o^2}{R}$
En consecuencia w es constante y el área utilizada por el líquido es w·h, mientras que la del vapor es w·(2R − h).

### 3.2 Balance del líquido

Al ser líquido saturado a presión constante, $\rho_L$ es constante.

$\frac{dV_L}{dt}=-\frac{\dot B_L}{\rho_L}\qquad$

El balance de energía, el estar siempre a T_sat, el calor recibido evapora el líquido, considerando el calor latente por kg evaporado.
$\dot B_L=\frac{\dot Q_{L,tot}}{h_V-h_L}$

Los flujos de calor, fueron especificados en la nomenclatura previa.

### 3.3 Balance de masa del vapor y velocidad

No todo lo evaporado sube, cuando se evapora un kilo de líquido, el nivel baja y queda libre un volumen igual a 1/ρ_L. Ese espacio no queda vacío, lo ocupa vapor saturado, con densidad ρ_V,sat.
$\dot m=\dot B_L\left(1-\frac{\rho_{V,sat}}{\rho_L}\right)\qquad$

ṁ es igual a cualquier altura, ya que se supone un estado pseudo-estacionario en el vapor donde su masa cambia lentamente comparada con el flujo que lo atraviesa.

La velocidad viene de la ecuación de continuidad.
$v(z)=\frac{\dot m}{\rho_V(z)\,A(z)}$

Esta es extremadamente baja y uumenta hacia el techo, ya que A(z) disminuye y ρ_V baja porque el vapor está más caliente.

### 3.4 Momentum

No se resuelve una ecuación de momentum porque, con estas velocidades y alturas, la presión es uniforme en todo el estanque, el supuesto isobárico la reemplaza. Por eso basta con P constante y la velocidad no sale de un balance de fuerzas sino de la ecuación de continuidad.

### 3.5 Balance de energía del vapor

Toma una fracción de vapor entre z y z + dz, el volumen es A(z)·dz y su área es w·dz. El balance de energía plantea que se acumula es igual a lo que entra menos lo que sale. Dividiendo por dz, queda por unidad de altura (W/m).
$\rho_V c_{p,V} A(z)\frac{\partial T_V}{\partial t}=\frac{\partial}{\partial z}\left(k_V A(z)\frac{\partial T_V}{\partial z}\right)-\dot m\,c_{p,V}\frac{\partial T_V}{\partial z}+(1-\eta_w)\,U_V\,w\,(T_{air}-T_V)$

Donde el primer término es el acumulativo, el segundo el conductivo, el tercero es el vapor que sube y el último corresponde a calor que viene de la pared del estanque.
En estado estacionario hay un equilibrio entre la pared que calienta el vapor y el flujo ascendente que lo enfría trayendo vapor frío desde la interfaz, más una pequeña conducción hacia abajo. Este equilibrio fija el perfil T_V(z) y la temperatura del BOG.

### 3.6 Condiciones de borde e iniciales

En la interfaz (z = h), T_V = T_sat. El vapor en contacto con el líquido saturado está a la misma temperatura siendo una condición de temperatura fija.
En el techo (z = 2R), flujo de calor nulo. Esto se debe a que A(2R) = 0 y no hay área por donde conducir calor hacia el exterior.

Las condiciones iniciales V_L(0) = LF₀·V con LF₀ = 0,95; el estanque esta casi lleno. Como referencia, en LC-39B la NASA usa un espacio de vapor mínimo de 10 % [14]. Por otro lado, T_V(z, 0) = T_sat, el estanque recién llenado tiene todo el vapor frío, desde ese punto el vapor se calienta hasta el perfil estacionario.

### 3.7 BOG y métricas

BOG viene del balance de masa del vapor, donde lo que se evapora (B_L) se divide entre lo que sale por la válvula (BOG) y lo que se queda acumulado en el vapor (dm_V/dt)
$\dot B=\dot B_L-\frac{dm_V}{dt}\qquad$

Donde m_V es la masa total de vapor, proveniente de:
$m_V=\int_h^{2R}\rho_V A\,dz\qquad$

Finalmente BOR, es la métrica de rendimiento qué nos da la fracción del líquido se pierde por día.

$BOR=\frac{86400\,\dot B}{m_L}$

### 3.8 Relaciones constitutivas

U_o es la conducción a través de un cascarón esférico de aislación, entre los radios R y R_o, con conductividad k_eff. La resistencia térmica es:
$R_t=\frac{1}{4\pi k_{eff}}\left(\frac{1}{R}-\frac{1}{R_o}\right)=\frac{t}{4\pi k_{eff}\,R\,R_o}$

Definimos U a partir de área externa, esta queda:
$U_o=\frac{k_{eff}\,R}{R_o\,t}$

No se consideran las resistencias de la convección exterior e interior, porque son mucho menores que la de la aislación al vacío. Para calibrar k_eff se utilizó el estanque LC-39 de NASA (3 218 m³ y 1,2 m de perlita) [14] y se ajustó k_eff hasta que el modelo diera su BOR, el resultado fue k_eff = 0,00272 W/m·K. Para el NH₃ se usó U = 0,25 W/m²K para un estanque de 5 000 t con 0,3 m de aislación [D3]. Esto fue contrastado con la esfera de 40 000 m³ [D5]. Propiedades ρ_V, c_p,V y k_V se evalúan con CoolProp a la temperatura local y P constante.

### 3.9 Balances globales (base de la verificación)

Permiten ver si el código resuelve bien las ecuaciones, cumpliendo con que no se creó ni se destruyó masa ni energía. El error relativo de estos balances es < 3·10⁻⁵, frente al criterio de < 1 %.

Balance de masa:
$m_{L,0}+m_{V,0}=m_L+m_V+\int\dot B\,dt\qquad$

La integral es la masa total de BOG acumulada.

Balance de energía:
$\int\dot Q_{tot}\,dt=\Delta\left(m_L h_L+H_V\right)+\int\dot B\,h_{BOG}\,dt$

El volumen del estanque es fijo y la presión es constante, por lo que el término P·V no cambia y el balance de energía se deja en términos de entalpía.

## 4. Modelo técnico-económico

El modelo físico entrega el BOG de cada estanque. Se convierte ese BOG y el tamaño de los estanques a terminos monetarios, con el fin comparar configuraciones que almacenan lo mismo (200 000 m³).

- 1 Configuraciones: Para cada tamaño V se usan N = ⌈200 000/V⌉ estanques iguales. Si N·V supera los 200 000 m³ (por ejemplo: 43 × 4 732 = 203 476 m³), se baja el llenado de todos para que almacenen la misma masa, LF = 0,95·200 000/(N·V). De este modo todas guardan exactamente el mismo producto y la capacidad de sobra se paga en CAPEX pero no almacena.

- 2 CAPEX: Incluye los estanques más un relicuefactor:
Estanques: C_t(V) = 1,3 × 7,354·10⁴ · V^0,621 USD-2023 cada uno, multiplicado por N; donde 1,3 es el factor de instalación.
El exponente n = 0,621 < 1 es la economía de escala, duplicar el volumen no duplica el costo. Por eso N estanques chicos cuestan más que uno grande del mismo volumen total.
Relicuefactor: se dimensiona al BOG total de la configuración, con un margen de 20 %, y su costo escala con la capacidad: C = C₀·(X/X₀)ⁿ.
LH₂: X es la capacidad en t/d de BOG.
NH₃: X es la potencia del compresor en kW.
Por ende, menos BOG implica un relicuefactor más pequeño y barato.

- 3 OPEX (costo anual):
$OPEX=\dot B_{total}\,e\,p_e+f_{O\&M}\,C_{reliq}\qquad$

El primer término es la electricidad para relicuar todo el BOG del año. Es el BOG anual (kg) × consumo específico e (kWh/kg) × precio p_e (USD/kWh). El segundo término es la mantención del relicuefactor, 4 % de su CAPEX por año. Diferencia entre productos está en e; 9 kWh/kg para LH₂ y 0,132 kWh/kg para NH₃.

- 4 Costo total en tiempo: 
CAPEX se paga al inicio y el OPEX todos los años. Para sumarlos hay que descontar el OPEX futuro con la tasa i.

$a(i,H)=\frac{1-(1+i)^{-H}}{i}$

a(i,H) es el factor de anualidad, este se entiende como: cuánto vale hoy pagar 1 USD al año durante H años. Con i = 8 %, a(i, 25) ≈ 10,7. Esto implica que 25 años de OPEX son ~10,7 años de OPEX pagados hoy.

$CT(H)=CAPEX+OPEX\cdot a(i,H)\qquad$

- 5 Comparación con referencia:
$VAN(H)=CT_{ref}(H)-CT(H)$

VAN nos permite saber si la configuración es rentable (VAN > 0) en un horizonte de tiempo H. La referencia es: LH₂ 43 × 4 732 m³ y NH₃ 4 × 54 000 m³. Si una configuración tiene menor CAPEX y menor OPEX que la referencia no tiene que esperar payback, es mas conveniente.

- 6 Umbral de sobrecostos:
A partir de CT busca saber cuánto sobrecosto p puede tener cada estanque antes de empatar con la referencia.

$p_{max}=\frac{CT_{ref}(H)-C_{reliq}-OPEX\cdot a(i,H)}{N\,C_t(V;n)}-1$

| Elemento | Expresión / valor | Fuente |
| Configuraciones | N = ⌈200 000 / V⌉ estanques iguales | [7] |
| CAPEX estanque LH₂ | 1,3 × 7,354·10⁴ · V^0,621 USD-2023 | [7] |
| CAPEX estanque NH₃ | 40 MUSD a 54 000 m³, n = 0,6 | [18] / [D1] |
| Relicuefactor LH₂ | 30 MUSD a 6 t/d, n = 0,8; 9 kWh/kg | [16] |
| Relicuefactor NH₃ | 0,7 MUSD a 67 kW; 0,132 kWh/kg | [18] |
| Margen del relicuefactor | 20 % sobre el BOG total | Supuesto |
| Electricidad | 0,10 USD/kWh | [D2] |
| Tasa de descuento; O&M relicuefactor | 8 %; 4 %/año | [7] |
| Referencia | LH₂ 43 × 4 732 m³ (LC-39B); NH₃ 4 × 54 000 m³ | [14] [15] |


## 5. Métodos numéricos

### 5.1 Código original (CryoEvap)

Usando el código [13] se tiene que, la idea central parte del método de líneas, primero se discretiza solo el espacio (la altura z). De este modo la ecuación en derivadas parciales se convierte en un sistema de ecuaciones diferenciales ordinarias, una por nodo (la temperatura de cada nodo), más una para el volumen de líquido V_L, después se define un integrador estándar. El vector de estado es y = [V_L, T₀, T₁, …, T_N].
El vapor ocupa desde la interfaz (h) hasta el techo. A medida que el líquido se evapora, h baja y el dominio del vapor crece. Para no agregar nodos, se $\chi = (z − h)/(H − h)$, que va de 0 a 1, con nodos fijos.
Propiedades promedio ρ_V, c_p,V y k_V se calculan una única vez, como promedio sobre toda la columna de vapor. En consecuencia la ecuación queda con una difusividad α constante. Para la integración se usa solve_ivp con RK45 (Runge-Kutta) y una tolerancia de 10⁻⁶.

### 5.2 Implementación de la modificación (SphericalTank)

| Elemento | Método | Parámetros |
| Discretización espacial del vapor | Volúmenes finitos, grilla adimensional ζ = (z − h)/(2R − h) | 61 nodos |
| Conducción en caras | Diferencia central, k promedio de nodos vecinos | — |
| Advección | Upwind de 1.er orden | — |
| Gradiente en la interfaz (Q_VL) | Diferencia descentrada de 2.º orden | — |
| Altura de líquido h(V_L) | Raíz de la cúbica con `brentq` | xtol = 10⁻¹² R |
| Integración temporal | `solve_ivp`, LSODA | rtol = atol = 10⁻⁷ |
| BOG | dm_V/dt con `np.gradient` (2.º orden) | Δt de registro 30 min |

### 5.3 Estabilidad, precisión y problemas encontrados

- Por qué LSODA y no RK45: el límite de estabilidad de los métodos explícitos:
En un método explícito (RK45), el paso de tiempo no lo fija la precisión, lo fija la estabilidad. A mayor paso, la solución oscila y diverge. RK45 lo detecta y disminuye el paso automáticamente volviéndose lento. En el caso del cilindro cada paso tiene 6 evaluaciones y en cada una se calculan propiedades con CoolProp. Por ende, tardó más de 20 min. No obstante, el problema no necesita pasos grandes, porque el BOG cambia en horas o días. Que el sistema tenga escalas de tiempo rápidas y lentas es la definición de sistema rígido. Es por eso que LSODA detecta la rigidez y cambia a BDF, un método implícito. Así el paso lo decide la precisión (rtol = atol = 10⁻⁷) y no la estabilidad.

- Independecia malla:
| Nodos | 11 | 21 | 41 | 61 | 81 | 121 |
| BOG (kg/h) | 53,467 | 53,407 | 53,377 | 53,368 | 53,363 | 53,358 |
| Desviación vs. 121 nodos (%) | 0,205 | 0,093 | 0,037 | 0,019 | 0,009 | 0 |

BOG baja a medida que se refina la malla y se estabiliza, no oscila señal de un buen comportamiento. Con 61 nodos el error es 0,02 % frente a 121, por lo que es un equilibrio entre costo y precisión.

### 5.4 Verificación

| Prueba | Resultado | Criterio |
| Solución analítica de h(t) (U_V = 0; Burton 2023, App. B.2) | error máx. 2,7·10⁻⁴ | — |
| Balance de masa (caso analítico / Stochl & Knoll) | −2,2·10⁻⁶ / −8,7·10⁻⁷ | < 1 % |
| Balance de energía (caso analítico / Stochl & Knoll) | −2,7·10⁻⁵ / −6,8·10⁻⁶ | < 1 % |
| Validación Stochl & Knoll (4,89 m³ LH₂, 3,5 W/m²) | 4,47 vs. 4,7 SCMH (−4,9 %) | — |

!(analisis_bog/figuras/fig1_verificacion_analitica.png)
!(analisis_bog/figuras/fig2_validacion_stochl_knoll.png)

- Solución analítica de h(t) (U_V = 0, [4]):
Si U_V = 0, no entra calor al vapor, el vapor se queda a T_sat, no hay gradiente y Q_VL = 0. Solo entra Q_L,in = U_L·w·h·ΔT, w es constante, queda una ecuación diferencial en h. Esto comprueba la geometría esférica (w, A_L, V_L(h)) y la integración del líquido.

- Balances globales de masa y energía:
Masa: lo que perdió el estanque (Δm_L + Δm_V) debe ser igual a la integral del BOG que salió.
Energía: el cambio de entalpía del contenido debe ser igual a la integral del calor que entró menos la entalpía que se llevó el BOG.

Estos balances no se imponen en el código, se calculan después de la simulación a partir de los resultados. al tener errores de 10⁻⁶ (masa) y 10⁻⁵ (energía), el esquema es conservativo.

- Validación con Stochl & Knoll:
Se considero de base estanque de LH₂ de 4,89 m³, flujo de calor de 3,5 W/m², BOG estacionario medido de 4,7 SCMH [4].El modelado fue el estanque es elipsoidal, se modela como una esfera del mismo volumen [4].  El resultado fue que el modelo da 4,47 SCMH, un 4,9 % por debajo de la medición. Un error menor a 5 % es del mismo orden que el que obtuvo Burton [4] con su modelo esférico, esto se debe a entradas de calor que no se modelan (soportes, cañerías, válvulas), la suposición de que el flujo de calor es uniforme en toda la superficie y la aproximación elipsoide-esfera.


## 6. Resultados

### 6.1 Caso base vs. caso nuevo: cilindro vs. esfera

Condiciones: mismo volumen interno, mismo U_o, LF₀ = 0,95, Magallanes, η_w = 0,7, estado estacionario.
Caso base: cilindro vertical H/D = 1 (`Tank` original). Caso nuevo: esfera (`SphericalTank`).
Diferencia = (esfera − cilindro)/cilindro.

| Producto | V (m³) | BOR cil. (%/d) | BOR esf. (%/d) | BOG cil. (kg/h) | BOG esf. (kg/h) | Δ BOG (%) | Δ área ext. (%) | T_BOG cil. (K) | T_BOG esf. (K) |
| LH₂ | 1 000 | 0,0946 | 0,0922 | 2,65 | 2,58 | −2,6 | −5,1 | 20,6 | 21,9 |
| LH₂ | 4 732 | 0,0545 | 0,0513 | 7,23 | 6,80 | −5,9 | −8,1 | 20,6 | 21,9 |
| LH₂ | 40 000 | 0,0261 | 0,0239 | 29,25 | 26,74 | −8,6 | −10,3 | 20,6 | 21,9 |
| LH₂ | 200 000 | 0,0152 | 0,0137 | 84,97 | 76,58 | −9,9 | −11,3 | 20,6 | 21,9 |
| NH₃ | 1 000 | 0,0537 | 0,0479 | 14,48 | 12,93 | −10,8 | −10,7 | 243,4 | 257,6 |
| NH₃ | 10 000 | 0,0246 | 0,0216 | 66,29 | 58,37 | −11,9 | −11,7 | 244,4 | 258,3 |
| NH₃ | 54 000 | 0,0139 | 0,0122 | 202,94 | 177,79 | −12,4 | −12,1 | 244,9 | 258,5 |

!(analisis_bog/figuras/fig18_esfera_vs_cilindro.png)

- 1 Por qué la esfera evapora menos:
Para un mismo volumen, la esfera tiene menor área, sin aislación, tiene −12,6 % de área que el cilindro cilindro. En estado estacionario, menos área significa menos calor y menos calor significa menos BOG.

- 2 Por qué Δárea no da −12,6 % y crece con el volumen:
La tabla usa el área exterior, considerando la aislación. El efecto es fuerte en LH₂, que tiene 1,2 m de aislación. En un estanque de 1000 m³, la aislación equivale a un 20 % del radio. A medida que el estanque crece, el espesor pesa menos frente al radio y área se acerca al −12,6 %. Debido a esto la ventaja de la esfera aumenta con la escala.

- 3 Por qué en NH₃ ΔBOG ≈ Δárea y en LH₂ queda por debajo:
Para el NH₃ la fracción es igual en ambas geometrías. Por lo tanto, la diferencia de BOG es solo la diferencia de calor y el ΔBOG ≈ Δárea. Para el LH₂ el cilindro convierte en evaporación una fracción menor de su calor a comparación de la esfera, esto compensa su mayor área, por eso ΔBOG (−2,6 %) queda menor que Δárea.

- 4 Por qué T_BOG es mayor en la esfera:
Con LF = 0,95, el espacio de vapor de la esfera es una cúpula, su sección transversal se angosta hacia arriba. En consecuencia el calor de la pared se reparte en menos gas, así que el vapor se calienta más. Por otro lado, el cilindro no tiene calentamiento por el techo, así que su T_BOG queda subestimada.

- 5 Conexión con la métrica de rendimiento:
BOR baja con el volumen en ambas geometrías: LH₂ pasa de 0,095 a 0,015 %/d. La razón es que área/volumen ∝ V^(−1/3), los estanques grandes pierden proporcionalmente menos. Por ejemplo: La esfera evita 84,97 − 76,58 = 8,4 kg/h, se traduce en 73 t/año. Con un precio de 5 USD/kg [D4], equivale a 0,37 MUSD/año de producto que no se pierde.

### 6.2 Configuraciones a 200 000 m³ (resultado principal)

| Producto | Configuración | BOG total (t/año) | BOR (%/d) | CAPEX total (MUSD) | OPEX (MUSD/año) | VAN 25 años vs. ref. (MUSD) |
| LH₂ | 2 000 × 100 m³ | 11 582 | 0,236 | 3 532 | 18,18 | −2 832 |
| LH₂ | 200 × 1 000 m³ | 4 523 | 0,092 | 1 486 | 7,72 | −675 |
| LH₂ | 43 × 4 732 m³ (ref.) | 2 545 | 0,052 | 845 | 4,60 | 0 |
| LH₂ | 5 × 40 000 m³ | 1 171 | 0,024 | 376 | 2,29 | +494 |
| LH₂ | 1 × 200 000 m³ | 671 | 0,014 | 207 | 1,40 | +672 |
| NH₃ | 200 × 1 000 m³ | 22 656 | 0,048 | 733 | 0,38 | −575 |
| NH₃ | 20 × 10 000 m³ | 10 228 | 0,022 | 292 | 0,19 | −132 |
| NH₃ | 4 × 54 000 m³ (ref.) | 5 849 | 0,012 | 161 | 0,11 | 0 |
| NH₃ | 1 × 200 000 m³ | 3 710 | 0,008 | 88 | 0,08 | +73 |

!(analisis_bog/figuras/fig10_BOG_total_200k.png)
!(analisis_bog/figuras/fig11_CAPEX_total_200k.png)

Todas las configuraciones almacenan la misma masa: N = ⌈200 000/V⌉ estanques iguales. VAN es positivo cuando la configuración es mejor que la referencia y viceversa.

En un estanque el calor que entra es proporcional a su área, y el área crece como V^(2/3). El volumen crece más rápido que el área, por ende los estanques grandes pierden proporcionalmente menos. Con la aislación de LH₂ (1,2 m), los estanques pequeños tienen un área exterior proporcionalmente aún mayor (R_o/R), saliendo perjudicados. El costo de un estanque es C = a·V^n con n < 1 para la economía de escala, duplicar el volumen no duplica el costo, donde el CAPEX total es (N·V^n ∝ V^(n−1)).
El OPEX es la electricidad para relicuar el BOG más el O&M del relicuefactor (4 % de su CAPEX), este es no tiene un gran peso en el especial en el caso del amoníaco. A partir de lo anterior, decimos que una configuración domina a otra cuando tiene a la vez menor CAPEX y menor OPEX.

### 6.3 Umbral de sobrecosto

Sobrecosto máximo del estanque de 200 000 m³ sobre la correlación de CAPEX con el que todavía conviene frente a la referencia.

| Producto | Exponente n | 1 año | 5 años | 10 años | 25 años |
|---|---|---|---|---|---|
| LH₂ | 0,62 (base) | 342 % | 347 % | 352 % | 359 % |
| LH₂ | 0,75 | 178 % | 182 % | 186 % | 192 % |
| LH₂ | 0,90 | 63 % | 66 % | 69 % | 74 % |
| LH₂ | 1,00 | 15 % | 18 % | 20 % | 24 % |
| NH₃ | 0,60 (base) | 83 % | 83 % | 83 % | 83 % |
| NH₃ | 0,75 | 50 % | 50 % | 50 % | 50 % |
| NH₃ | 0,90 | 23 % | 23 % | 23 % | 24 % |
| NH₃ | 1,00 | 8 % | 8 % | 8 % | 8 % |

!(analisis_bog/figuras/fig17_umbral_sobrecosto_200k.png)

$p_{max}=\frac{CT_{ref}(H)-C_{reliq}-OPEX\cdot a(i,H)}{N\,C_t(V;n)}-1$

Nos planteamos la pregunta ¿Cuánto más caro que lo que predice la correlación puede salir el estanque grande, aun así costar en total lo mismo que la referencia?

El exponente n mide la economía de escala, también la correlación está dada por: 50 000 m³ para LH₂ y 54 000 m³ para NH₃. Con un n mayor hay menos economía de escala, el estanque grande es más caro en la correlación y el margen es menor. Esta casi no depende del horizonte, H aparece solo en OPEX·a(i,H). Lo que suma al umbral con el tiempo es el ahorro anual de OPEX frente a la referencia. De esto se entiende que el umbral lo fija la economía de escala del CAPEX, no las pérdidas. Si una cotización para el estanque de 200 000 m³ sale con un sobrecosto menor que p_max respecto de la correlación es conveniente, en caso contrario no lo es.

### 6.4 Sensibilidades y respuesta a la brecha de la CR1

η_w es la fracción del calor de la pared del vapor que baja por la pared hasta la interfaz, en vez de calentar el gas. El BOG cambia entre −3 % y +5, dependiendo si este esta entre 0,5 y 0,95, esto se debe a que con LF = 0,95, el espacio de vapor es pequeño y recibe poco calor comparado con el líquido.

k_eff y Q_extra no son identificables con LC-39 y LC-39B; con Q_extra = 0 y k_eff +9,3 % el error queda en ±9,4 %. En estado estacionario el BOG es proporcional a k_eff, por ende +9,3 % de k significa +9,3 % de BOG.

!(analisis_bog/figuras/fig16_calibracion_perdidas_fijas.png)

## 7. Conclusiones, limitaciones y trabajo futuro

### 7.1 Conclusiones

- 1 El modelo esférico funciona y es confiable:
Balances de masa y energía < 3×10⁻⁵. Solución analítica con error 2,7×10⁻⁴. Stochl & Knoll −4,9 %. Malla independiente (0,019 %). Sección 5.3-5.4

- 2 La esfera reduce el BOG frente al cilindro, y la ventaja crece con la escala:
ΔBOG de −2,6 % a −9,9 % en LH₂ y de −10,8 % a −12,4 % en NH₃, tiende al −12,6 % geométrico. Sección 6.1

- 3 La decisión la mueve el CAPEX, no las pérdidas:
El OPEX aporta 5 % del VAN en LH₂ y < 1 % en NH₃, el ahorro de BOG justifica un 4 % de inversión extra. Sección 6.2

### 7.2 Limitaciones

- 1: Pérdidas fijas no identificables, con LC-39 y LC-39B no se pueden separar k_eff y Q_extra, y queda un error de ~9 % en el BOG absoluto. Por otro lado, η_w no tiene validación experimental [4][5] y su efecto es acotado entre −3 % y +5 % de BOG. H₂ normal, sin conversión orto-para, subestima el BOG si el líquido no está totalmente convertido a para-H₂. Finalmente T ambiente constante representa el BOG promedio.

- 2: El NH₃ refrigerado se guarda en cilindros, no en esferas este es un caso hipotético. El cilindro omite el calor del techo hacia el vapor, lo que no permite saber la ventaja real de la esfera.

- 3: CAPEX de LH₂ extrapolado sobre 4 732 m³ [14]. Relicuefactor de LH₂ extrapolado bajo 6 t/d. Sin cargas, descargas, en un terminal real, el BOG de las operaciones puede dominar [6][7].

### 7.3 Trabajo futuro

- 1: Datos de BOR de un tercer estanque, mediciones separadas de las pérdidas por soportes, para separar k_eff de Q_extra y validar η_w con perfiles de temperatura medidos en esferas.

- 2: Comparar para NH₃ el cilindro con la esfera, con condiciones de configuraciones reales.

- 3: Cotizaciones de estanques grandes de LH₂ para comparar con el umbral y agregar al modelo las cargas y descargas [6][7].

## 8. Referencias

**Bibliográficas**
[1] Al Ghafri, S. Z. S., Swanger, A., Jusko, V., Siahvashi, A., Perez, F., Johns, M. L., & May, E. F. (2022). Modelling of liquid hydrogen boil-off. Energies, 15(3), 1149. https://doi.org/10.3390/en15031149
[2] Majumdar, A. K., Steadman, T. E., & Maroney, J. L. (2007). Numerical modeling of propellant boiloff in cryogenic storage tank (NASA/TM—2007–215131). NASA Marshall Space Flight Center. [referencia industrial]
[3] Wang, Z., & Mérida, W. (2024). Thermal performance of cylindrical and spherical liquid hydrogen tanks. International Journal of Hydrogen Energy, 53, 667–683. https://doi.org/10.1016/j.ijhydene.2023.11.287
[4] Burton, A. (2024). Modelling and simulation of the evaporation of cryogenic liquids in spherical tanks [Independent Research Project, MSc Applied Computational Science and Engineering]. Imperial College London. https://github.com/ese-msc-2022/irp-aeb23
[5] Huerta, F., & Vesovic, V. (2021). CFD modelling of the isobaric evaporation of cryogenic liquids in storage tanks. International Journal of Heat and Mass Transfer, 176, 121419. https://doi.org/10.1016/j.ijheatmasstransfer.2021.121419
[6] Krog, H. A., & Berstad, D. (2025). Strategies for zero boil-off liquid hydrogen transfer: an export terminal case study. arXiv:2512.04609.
[7] Restelli, F., Jiao, F., Norris, B., Trusler, J. P. M., Siahvashi, A., May, E. F., Pellegrini, L. A., Johns, M., & Al Ghafri, S. Z. S. (2026). Dynamic simulation of a liquefied hydrogen export terminal. Energy, 342, 139715. https://doi.org/10.1016/j.energy.2025.139715
[8] Huerta, F., & Vesovic, V. (2019). A realistic vapour phase heat transfer model for the weathering of LNG stored in large tanks. Energy, 174, 280–291. https://doi.org/10.1016/j.energy.2019.02.174
[9] Huerta, F., Tapia, I., & Vesovic, V. (2025). A 1-D model for the non-isobaric evaporation of cryogenic liquids in storage tanks. Journal of Energy Storage, 117913. https://doi.org/10.1016/j.est.2025.117913
[10] Migliore, C., Salehi, A., & Vesovic, V. (2017). A non-equilibrium approach to modelling the weathering of stored liquefied natural gas (LNG). Energy, 124, 684–692.
[11] Singh, S. K., Sharma, A., & Atrey, M. D. (2025). Experimental investigation of cryogen storage in isobaric and non-isobaric conditions. Applied Thermal Engineering, 277, 127044.
[12] Jusko, V., Al Ghafri, S. Z. S., & May, E. F. (2026). Predictive simulation of thermal stratification and transient boil-off from cryogenic liquids using "shortcut" convection. Energies, 19, 3605. https://doi.org/10.3390/en19153605
[14] NASA Kennedy Space Center / U.S. DOE (2021). *New liquid hydrogen sphere at LC-39B* [presentación]. https://www.energy.gov/sites/default/files/2021-10/new-lh2-sphere.pdf 
[15] Kriegsmann, E., Santodomingo, A., & Dalmasso, C. (2025). *NH3 Power-to-Ammonia*. International PtX Hub (GIZ). https://ptx-hub.org/wp-content/uploads/2025/05/250425_Paper-Ammoniak_V2-2.pdf
[16] Choi, M., Jung, W., Lee, S., Joung, T., & Chang, D. (2021). Thermal efficiency and economics of a boil-off hydrogen re-liquefaction system considering the energy efficiency design index for liquid hydrogen carriers. *Energies*, 14(15), 4566. https://doi.org/10.3390/en14154566
[17] McDermott & Gasconsult. *Optimised Hydrogen Liquefaction Feasibility Study* (Low Carbon Hydrogen Supply 2, Stream 1 Phase 1; BEIS P.O. 415000049193). UK Department for Business, Energy & Industrial Strategy. https://assets.publishing.service.gov.uk/media/64678ebe628371000c3a8918/HYS2105_Gasconsult_Final_Feasibility_Report__Public_.pdf
[18] Jano-Ito, M. A., & Valera-Medina, A. (2024). Techno-economics of ammonia as an energy carrier. Exporting wind from the North Atlantic Ocean/North Sea to Wales. *The Journal of Ammonia Energy*, 02, 001–024. https://doi.org/10.18573/jae.26
[19] IRENA & AEA (2022). *Innovation Outlook: Renewable Ammonia*. International Renewable Energy Agency.

**Código**

[13] CryoEvap: https://github.com/felipehuerta17/CryoEvap (commit 7f2424a).

**Fuentes de datos**

D1. IEA (2023). *Global Hydrogen Review 2023 – Assumptions Annex* — costo de estanque de NH₃ (junto con [18]).
D2. Intratec (2026). Precio de la electricidad industrial en Chile — 0,10 USD/kWh.
D3. Cheresources — U = 0,25 W m⁻² K⁻¹ para un estanque de NH₃ de 5 000 t.
D4. NASA, *Cold Facts* — precio del LH₂ (~5 USD/kg), usado en el costo nivelado y en las sensibilidades.
D5. arXiv:2412.11720 — BOR de un estanque esférico de 40 000 m³ (contraste en `calibracion.py`).
D6. Dirección Meteorológica de Chile, Servicios Climáticos. Climatología de estaciones (Punta Arenas y Valparaíso/Quintero). https://climatologia.meteochile.gob.cl — temperatura ambiente media anual de los puertos (Magallanes ≈ 7 °C, Quintero ≈ 13 °C).