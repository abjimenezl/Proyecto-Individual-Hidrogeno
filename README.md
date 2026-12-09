# Modelación 1D estanques esféricos para almacenamiento a gran escala

Se realizó una modelación 1D de estanques esféricos para determinar el tamaño de implementación, a partir de esto se encontró que la escala determina el costo, por lo que a mayor capacidad, se reducen los costos.

![Análisis CAPEX BOG](analisis_bog/figuras/cr2_capex_bog_realista.png)

**Figura 1.** 
η_w = 0,7, estado estacionario, sin carga ni descarga, 200 000 m³ totales.


## Contenido

1. [Tecnología e impacto en la transición energética](#1-tecnología-e-impacto-en-la-transición-energética)
2. [Brecha, modificación y resultado principal](#2-brecha-modificación-y-resultado-principal)
3. [Verificación del código](#3-verificación-del-código)
4. [Estructura del repositorio](#4-estructura-del-repositorio)
5. [Cómo ejecutar](#5-cómo-ejecutar)
6. [Documentación del proyecto](#6-documentación-del-proyecto)
7. [Referencias](#7-referencias)
8. [Declaración de uso de IA](#8-declaración-de-uso-de-ia)


## 1. Tecnología e impacto en la transición energética

### 1.1 Almacenamiento criogénico de LH₂ y NH₃

Se busca almacenar LH₂ y NH₃ en condiciones criogénicas, 20.4 K y 239.8 K, respectivamente [1]. Considerando presión atmosférica 1 atm. Estos serán almacenados en un estanque esférico aislado (doble pared, vacío, perlita / microesferas) [2].

### 1.2 Boil-off gas (BOG)

El BOG (Boil Of Gas) es la evaporación de la fase líquida debido al flujo de calor externo que entra por las paredes del estanques debido a la diferencia de temperatura entre el contenido del estanque y el ambiente [1], a partir de esto se puede obtener la razón de evaporación o BOR (Boil of Ratio) 0,4 %/día para un estanque de 50 m³ y 0,06 %/día para uno de LH₂ de 20 000 m [1], este gas se ventea para evitar el aumento de presión dentro del estanque [3] [4], el cual puede causar que este falle [4]. No obstante, esto solo es posible con el hidrógeno, ya que el amoníaco al ser un compuesto tóxico este debe relicuar, lo que se traduce en un costo extra, de igual manera es factible relicuar el hidrógeno [4][7].  

### 1.3 Por qué estanques esféricos

Se utilizan estanques esféricos ya se tiene una menor relación área/volumen en relación al cilindro [3]; la NASA utiliza este tipo de estanques por lo que tienen una aplicación real [2]. A pesar de tener una mayor temperatura ya que cerca del techo el radio de la sección es menor, por lo que el calor de la pared se reparte en menos volumen de vapor [4], provocada por una mayor transferencia de calor justo bajo la interfase;cabe recalcar que el perfil de temperarura esta asocicado al nivel de llenado del estanque[5]. La relación del área superficial permite tener menos BOG [3], en consecuencia menos pérdidas. 

### 1.4 Impacto en la transición energética y en Chile

Chile busca ser uno de los principales actores en el mercado mundial del hidrógeno y amoníaco verde, en consecuencia es importante la infraestructura necesaria para el almacenamiento de estos, para su posterior exportación. El proyecto de Magallanes presentaba un gran desafío, ya que no se tiene la capacidad de almacenamiento a la escala necesaria [6], como el tamaño de los estanques para tener un proyecto viabiable económicamente, debido al alto costo de tener estanques pequeños para grandes cantidades y pérdidas por BOG asociados a estos [7].

## 2. Brecha, modificación y resultado principal

### 2.1 Brecha en la literatura

La primera brecha se debia a que el modelo desarrollado en Cryoevap solo consideraba estanques cilindros. Relacionada esta, el modelo 1D isobárico de esferas no cuenta con una verificación a escala industrial. En consecuencia en la CR1, se definieron como "gaps" la validación a gran escala y ver como el parametro η_w afectaba la relación del BOG; este parametro de define como la fracción de calor que llega justo bajo la interfase, este calor proviende del flujo de calor externo.

También se identificó la brecha relacionada al tamaño de almacenamiento de estos estanques, ya que no hay un criterio establecido ni tampoco existen a la escala necesaria para la viabilidad económica de los proyectos presentes en Chile. A partir de esto se planteó la siguiente pregunta: ¿De qué tamaño conviene implementar estanques esféricos?

### 2.2 Modificación al código

| Componente | Archivo | Qué hace |
|---|---|---|
| Modelo esférico | `CryoEvap/cryoevap/storage_tanks/spherical_tank.py` | Se desarrollo el modelo esférico 1D isobárico|
| Caso base vs. caso nuevo | `analisis_bog/esfera_vs_cilindro.py` | Se comparo la relación BOG para ambas geometrías (cilíndrica y esférica)|
| Configuraciones a 200 000 m³ | `analisis_bog/configuraciones_200k.py` | Se hicieron análisis del BOG a distintas capacidades de almacenamiento, donde la máxima fue 200 000 m³ |
| Umbral de sobrecosto | `analisis_bog/umbral_sobrecosto.py` | Mide el margen de error en el precio en la conclusiones asociadas a construcción de estanques grandes |
| Calibración de la aislación | `analisis_bog/calibracion.py`, `calibracion_perdidas_fijas.py` | Calibración asociada a los estanques utilizados por la NASA y las pérdidas de estos (objetivo planteado en la CR2) |

El código original de CryoEvap no se modificó: corresponde al commit `7f2424a` [9]

### 2.3 Resultado principal

Los principales resultados obtenidos fueron:
     - 2 000 × 100 m³ evapora 17 veces más que 1 × 200 000 m³.
     - CAPEX: 43 × 4 732 m³ → 1 × 200 000 m³ baja de 845 a 207 MUSD (LH₂).
     - El ahorro de BOG justifica ≤ 4 % de inversión adicional (25 años, LH₂).
     - Esfera vs. cilindro H/D = 1: −3 a −12 % de BOG.
     - η_w 0,5–0,95: BOG −3 % a +5 % (respuesta a la brecha de la CR1).
A partir de los resultados obtenidos, notamos que conviene tener estanques de mayor tamaño, ya que tienen una menor evaporación. No obstante, eso debe principalmente a un factor geométrico y a la escalabilidad del proyecto, ya que para altos niveles de llenado de los estanques el parametro η_w no es determinante en relación a los costos asociados a pérdidas por BOG. 

Detalle de resultados y conclusiones: [`resultados.md`](resultados.md).

## 3. Verificación del código

| Prueba | Resultado | Criterio | Figura |

| Solución analítica de h(t) (U_V = 0) | error máx. 2,7·10⁻⁴| — | `fig1_verificacion_analitica.png` |
| Balance global de masa | error < 2,3·10⁻⁶ | < 1 % | — |
| Balance global de energía | error < 2,7·10⁻⁵ | < 1 % | — |
| Independencia de malla (61 vs. 121 nodos) | 0,019 % en BOG  | `fig3_independencia_malla.png` |
| Validación Stochl & Knoll (NASA, 4,89 m³ LH₂) | 4,47 vs. 4,7 SCMH (−4,9 %) | — | `fig2_validacion_stochl_knoll.png` |
| Calibración conjunta LC-39 / LC-39B | +9,3 % / −9,4 % | < 10 % | `fig16_calibracion_perdidas_fijas.png` |

La solución analítica apaga el calor hacia el vapor (U_V = 0) y Q_VL es despreciable. En ese caso, el calor que llega al líquido solo depende de cuánta pared está mojada, w·h. La altura del líquido viene de la ecuación 2Rh − h²/2 = constante − K·t, la cual tiene solución exacta. Esta solución compara la altura del código con la de la fórmula, mostrando que la geometría esférica (V_L(h), el área mojada w·h) y la integración en el tiempo están bien implementadas al obtener un error máximo es 0,027 %.

Los balances permiten verificar que la masa inicial (líquido + vapor) es igual a la masa final más todo el BOG que salió. De igual manera, que todo el calor que entró es igual al aumento de entalpía dentro del estanque más la entalpía que se llevó el BOG. Esto demuestra que el código no crea ni destruye masa ni energía. Los errores son 1 000 a 10 000 veces menores que el criterio pedido por el curso (1 %).

La independencia de malla repite la misma simulación con 11, 21, 41, 61, 81 y 121 nodos en el vapor y se compara el BOG. Esto dice que el resultado no depende de la discretización. Con 61 nodos, el BOG difiere solo 0,019 % del de la malla más fina, siendo un error despreciable.

La validación de Stochl & KnollEs un experimento de NASA con un estanque de LH₂ de 4,89 m³, con un flujo de calor conocido de 3,5 W/m² y llenado inicial de 95 %. Se midió el BOG en estado estacionario. Esto nos dice que el modelo predice un dato experimental real con 5 % de error aproximadamente. Por ende, prueba que modelo es razonable.

La calibración conjunta son dos estanques reales de al NASA, 3 218 y 4 732 m³. A partir de esto, se ajustó el parámetro (k_eff) para considerar los dos a la vez. Esto nos dice que a escala industrial el modelo reproduce ambos estanques dentro del 10 % acorde con lo planteado en la CR2.

## 4. Estructura del repositorio

```
Proyecto-Individual-Hidrogeno/
├── README.md                 # este archivo
├── modelo.md                 # modelo físico, esquema y ecuaciones
├── metodos_numericos.md      # métodos numéricos, estabilidad y precisión
├── resultados.md             # caso base vs. caso nuevo, análisis y conclusiones
├── ia/                       # prompts y conversaciones declarados (sección 8)
├── CryoEvap/                 # CryoEvap (Huerta & Vesovic), sin modificar salvo:
│   └── cryoevap/storage_tanks/spherical_tank.py   # ← modelo esférico (nuevo)
└── analisis_bog/             # scripts de análisis, figuras y resultados
    ├── run_all.py            # reproduce todo
    ├── parametros.py         # datos de entrada y sus fuentes
    ├── figuras/
    └── resultados/
```

## 5. Cómo ejecutar

**Entorno** (Python 3.13):

```bash
git clone https://github.com/abjimenezl/Proyecto-Individual-Hidrogeno.git
cd Proyecto-Individual-Hidrogeno
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r CryoEvap/requirements.txt
```

**Caso base** (cilindro vertical H/D = 1, `Tank` original de CryoEvap) **y caso nuevo**
(esfera del mismo volumen, `SphericalTank`):

```bash
cd analisis_bog
python esfera_vs_cilindro.py         # → figuras/fig18_esfera_vs_cilindro.png
```

**Verificación**:

```bash
python verificacion.py               # → fig1–fig3, resultados/verificacion.json
```

**Todos los resultados y figuras**:

```bash
python run_all.py
```

La tabla de qué script genera cada figura está en
[`analisis_bog/README.md`](analisis_bog/README.md#pasos-entradas-y-salidas).

## 6. Documentación del proyecto

| Archivo | Contenido | Criterios |
|---|---|---|
| [`modelo.md`](modelo.md) | Sistema, supuestos, esquema físico, ecuaciones | 3, 4, 5 |
| [`metodos_numericos.md`](metodos_numericos.md) | Métodos del código original y de la modificación; estabilidad y precisión | 6 |
| [`resultados.md`](resultados.md) | Caso base vs. caso nuevo, análisis, conclusiones, limitaciones y trabajo futuro | 9, 10 |

## 7. Referencias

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
D3. Cheresources — U = 0,25 W m⁻² K⁻¹ para un estanque de NH₃ de 5 000 t. https://www.cheresources.com/refnh3tanks.shtml
D4. NASA, *Cold Facts* — precio del LH₂ (~5 USD/kg), usado en el costo nivelado y en las sensibilidades.
D5. arXiv:2412.11720 — BOR de un estanque esférico de 40 000 m³ (contraste en `calibracion.py`).
D6. Dirección Meteorológica de Chile, Servicios Climáticos. Climatología de estaciones (Punta Arenas y Valparaíso/Quintero). https://climatologia.meteochile.gob.cl — temperatura ambiente media anual de los puertos (Magallanes ≈ 7 °C, Quintero ≈ 13 °C).

## 8. Declaración de uso de IA

**Nombre:** Alonso Jiménez **Proyecto:** P13 **Fecha:** 9/12/26

- [ ] Usé IA para escribir y modificar el código.
- [ ] Usé IA para documentar el código (comentarios, instrucciones de ejecución, etc).
- [ ] Usé IA para elaborar o mejorar figuras o el esquema físico que permitieran sacar conclusiones del proyecto.
- [ ] Usé IA para organización del proyecto y formatos de entrega.

| Herramienta (nombre y versión) | Para qué se usó | Archivos o secciones afectadas | Cómo verifiqué el resultado |
| Claude Opus 5.5 | Modificación y generación de código | CryoEvap | Mediante sesiones con el ayudante a cargo para corroborar sentido físico y termodinámico |
| Claude Opus 5.5 | Análisis técnico-económico del proyecto | analisis_bog | Mediante sesiones con el ayudante a cargo para corroborar sentido termodinámico y económico |

**a) Prompts o conversaciones relevantes**: 
- "debes usar la cantidad (BOG) en lugar de la proporción… recomendar escalas de almacenamiento en función de el horizonte"
- "Desarrolla la parte del codigo considerando lo propuesto previamente dado el contexto, siendo claro y consistente con lo propuesto en la CR2. También desarrolla la tabla de sobrecostos asociada. No agregues nada a github sin mi permiso."
- "A partir de lo que definimos que se debía realizar en la charla 2 y considerando la rúbrica de la ultima entrega, necesito que definas el plan a seguir para cumplir con lo solicitado"
- "necesito que me expliques claramente los puntos asociados a la rubrica, para poder escribir el read me y el modelo"

**b) Cómo usé la información entregada por la IA:** 
Se utilizó para la parte computacional y de organización del proyecto. No obstante, siempre se tuve criterio y se revisó la información entregada corroborando fuentes, que esta fuera fidedigna y que tuviera sentido físico, termodinámico y económico.

**c) Reflexión** (un párrafo propio, con al menos un error o limitación detectada y cómo se corrigió):
Es una herramienta muy útil que permite disminuir el tiempo y costo asociado a la parte computacional y ser un apoyo importante a la hora de dividir tareas y sentar las bases de los formato de entrega. Uno de los errores fue que en un inicio no consideraba la cantidad de BOG sino que la proporción con el total de almacenamiento (BOR) en función de un horizonte tiempo, esto se debió principalmente a un problema con la instrucción dada en un inicio. La forma de corregir esto es con un prompt estructurado que sea claro con la instrucción. 

Declaro que el texto de esta entrega es de mi autoría, que la información anterior es completa y veraz, y que puedo explicar todo el código entregado.

**Firma:** Alonso Jiménez López
