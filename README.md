# Conductividad térmica de la sílice cristalina por dinámica molecular
<<<<<<< HEAD
![Celda unidad](mem_tex/figures/render_unitcell_crystal.png)
=======
>>>>>>> bdc3772f9650dc958e357acdfbd3d9ebbc380b09

Repositorio del trabajo final de *Fenómenos de Transporte* (UNED). Aquí se recoge la implementación completa, los datos de simulación, el análisis y la memoria LaTeX utilizada para estimar la conductividad térmica de SiO₂ cristalino mediante dinámica molecular clásica no equilibrada.

**Resultado principal:** `k∞ = 4.69 ± 0.87 W·m⁻¹·K⁻¹` y camino libre medio efectivo `λ = 3.12 ± 0.77 nm`, obtenidos por extrapolación al límite termodinámico con el formalismo de Schelling.

---

## 1. Planteamiento del problema

La conductividad térmica de un dieléctrico no viene determinada por electrones libres, sino principalmente por la propagación de fonones a través de la red cristalina. Predecirla a partir de la estructura atómica requiere conectar dos escalas muy distintas: la dinámica de ángstroms y femtosegundos con una propiedad macroscópica medida en W·m⁻¹·K⁻¹.

El material elegido es el dióxido de silicio (SiO₂), relevante en geofísica, vidrios, cerámicas y microelectrónica. Su unidad estructural básica es el tetraedro `[SiO₄]⁴⁻`, y su respuesta térmica depende de la rigidez de los enlaces Si–O, de la masa relativa de Si y O, y de la dispersión fonón–fonón.

El objetivo de este proyecto es:

1. Construir y equilibrar superceldas periódicas de sílice cristalina.
2. Validar la estructura mediante funciones de distribución radial (RDF) y la estabilidad térmica/energética.
3. Imponer un flujo de calor controlado con el método de Müller–Plathe (rNEMD).
4. Obtener el gradiente térmico estacionario y aplicar la ley de Fourier.
5. Corregir los efectos de tamaño finido mediante extrapolación a celda infinita.

La memoria completa está en [`mem_tex/main.pdf`](mem_tex/main.pdf) y su fuente en [`mem_tex/main.tex`](mem_tex/main.tex).

---

## 2. Base física y metodológica

### 2.1 Conductividad térmica y ley de Fourier

En el régimen difusivo macroscópico:

$$
\mathbf{J} = -k \nabla T,
\qquad
k = -\frac{J}{dT/dz}.
$$

Desde la teoría cinética, la conductividad puede escribirse como

$$
k = \frac{1}{3}\rho c_v u \Lambda,
$$

donde `ρ` es la densidad, `c_v` el calor específico, `u` una velocidad fonónica media y `Λ` el recorrido libre medio. Esta expresión motiva el análisis de tamaño finito: cuando la longitud del dominio `L` es comparable a `Λ`, el transporte deja de ser puramente difusivo.

### 2.2 Campo de fuerzas BKS y electrostática PPPM

Las interacciones se modelan con el potencial de van Beest, Kramer y van Santen (BKS):

$$
\Phi_{ij}(r_{ij}) =
\frac{q_i q_j}{r_{ij}}
+ A_{ij} e^{-b_{ij} r_{ij}}
- \frac{c_{ij}}{r_{ij}^{6}}.
$$

La parte de Buckingham describe el solapamiento de corto alcance y la dispersión; la parte culombiana se resuelve con Ewald mediante PPPM. No se incluye el término de Buckingham para el par Si–Si porque la repulsión electrostática entre cationes ya impide un acercamiento excesivo.

Parámetros introducidos en LAMMPS (`units real`, kcal/mol y Å; `pair_style buck/coul/long 10.0`, `kspace_style pppm 1.0e-4`):

| Par | A | b (Å⁻¹) | c |
|---|---:|---:|---:|
| O–O | 31976.23 | 0.3623 | 4035.73 |
| O–Si | 415152.0 | 0.2052 | 3079.13 |
| Si–Si | 0.0 | 1.0000 | 0.0 |

Cargas: `q_Si = +2.4 e`, `q_O = -1.2 e`. El término atractivo `−c/r⁶` hace posible la llamada *catástrofe de Buckingham*, por lo que la minimización inicial y el integrador `nve/limit` son importantes antes de liberar la dinámica completa.

### 2.3 Green–Kubo: intento inicial

Se implementó primero el método de equilibrio de Green–Kubo, basado en la función de autocorrelación del flujo de calor (HCACF):

$$
k = \frac{1}{k_B T^2 V}
\int_0^\infty \frac{\langle \mathbf{q}(t)\cdot\mathbf{q}(0)\rangle}{3}\,dt.
$$

En la memoria se describe la integración acumulativa de la HCACF con `scipy.integrate.cumulative_trapezoid` y el promedio de las componentes x, y, z. Sin embargo, en sílice cristalina la integral presentaba oscilaciones persistentes y una convergencia muy lenta para los tamaños y tiempos disponibles. Por ello se abandonó como método de producción, aunque se conserva el script exploratorio en `src/lmmps_scripts/build_silica.lmp` y el archivo `hcacf.dat` de los logs.

### 2.4 Müller–Plathe (rNEMD)

El método de Müller–Plathe impone directamente un flujo de calor sin termostatos en la dirección de transporte:

1. Se divide la celda en capas perpendiculares al eje `z`.
2. Cada 500 pasos, `fix thermal/conductivity` intercambia los momentos lineales del átomo más rápido de la capa fría y del más lento de la capa caliente.
3. La energía acumulada intercambiada se lee de la variable `f_MP`.
4. Con el sistema en `NVE`, se alcanza un perfil de temperatura estacionario.
5. El flujo se calcula como

$$
J = \frac{\Delta E}{2 A \Delta t},
$$

donde `A = (3 × 7.12 Å)²` es el área transversal y el factor 2 tiene en cuenta las dos direcciones de flujo permitidas por la periodicidad.

Comandos LAMMPS clave:

```lammps
fix MP all thermal/conductivity 500 z 30
compute layers all chunk/atom bin/1d z lower 0.025 units reduced
fix TEMP all ave/chunk 100 5000 500000 layers temp file temp_profile.dat
thermo_style custom step temp etotal press f_MP
```

La implementación usa 30 capas para el intercambio y 40 *chunks* para el perfil térmico. El perfil se promedia en tres bloques de 500000 pasos; el análisis calcula una conductividad por bloque y promedia los tres valores.

### 2.5 Ajuste del gradiente

El perfil presenta un máximo en la región central (fuente caliente) y mínimos en los extremos (sumideros fríos). Para aislar el régimen difusivo se ajustan dos rectas por mínimos cuadrados:

- izquierda: `z ∈ [0.10 L, 0.50 L]`;
- derecha: `z ∈ [0.55 L, 0.95 L]`.

El gradiente usado es la media de los valores absolutos de ambas pendientes. Las zonas excluidas corresponden a los focos de intercambio, donde la distribución de velocidades está artificialmente perturbada y el transporte es parcialmente balístico.

### 2.6 Extrapolación al límite termodinámico

La resistencia térmica inversa de Schelling et al. satisface

$$
\frac{1}{k_{\mathrm{eff}}(L)} =
\frac{1}{k_\infty}\left(1 + \frac{\lambda}{L/2}\right).
$$

Se ajusta `1/k` frente a `1/L` con regresión lineal ponderada, usando `δ(1/k) = δk/k²`. El intercepto da `k∞` y la pendiente permite estimar `λ`.

---

## 3. Detalles de simulación

### 3.1 Celda cristalina

Se parte de una celda unidad trigonal (simetría P3) transformada afínmente en una celda ortogonal de 24 átomos: 8 Si y 16 O. El parámetro usado es `ℓ = 7.12 Å`, con densidad `ρ = 2211.3646 kg·m⁻³`, cercana a la empleada por Huang et al. (2009).

Se generaron superceldas `3 × 3 × n`, con `n` donde se mide el espesor en la dirección `z`:

| n | Átomos | L (nm) | Estado |
|---:|---:|---:|---|
| 2 | 576 | 1.42 | ensayo inicial / Green–Kubo |
| 4 | 864 | 2.85 | incluido en el ajuste |
| 6 | 1296 | 4.27 | incluido en el ajuste |
| 8 | 1728 | 5.70 | incluido en el ajuste |
| 10 | 2160 | 7.12 | incluido en el ajuste |
| 12 | 2592 | 8.54 | incluido en el ajuste |
| 14 | 3024 | 9.97 | simulado, excluido por convergencia |

Todas las direcciones usan condiciones periódicas (`boundary p p p`).

### 3.2 Secuencia de equilibrado y producción

La secuencia implementada en cada `build_silica.lmp` es:

| Etapa | Integrador / termostato | Pasos | Objetivo |
|---|---|---:|---|
| Minimización | `min_style cg` | — | eliminar solapamientos iniciales |
| Relajación suave | `nve/limit 0.01` | 20000 | evitar fuerzas excesivas |
| Rampa 1 → 50 K | `nvt` (Nosé–Hoover) | 50000 | calentamiento controlado |
| Rampa 50 → 300 K | `nvt` | 100000 | alcanzar temperatura objetivo |
| Equilibrado | `nvt temp 300 300 50` | 500000 | estabilizar T y energía |
| Equilibrado rNEMD | `nve` + `fix MP` | 500000 | establecer gradiente |
| Producción | `nve` + `fix MP` + `ave/chunk` | 2000000 | muestreo del perfil |

El paso de tiempo de producción es `0.766 fs`, por lo que la fase de producción dura aproximadamente `1.53 ns`. Las primeras etapas usan pasos reducidos (`0.0005` y `0.001` en las unidades `real` de LAMMPS). Durante la producción se elimina el momento lineal global con `fix momentum`.

Los logs muestran que la energía total del caso `3 × 3 × 8` se estabiliza en torno a `−7.6928 × 10⁵ kcal/mol` al pasar a `NVE`, con temperatura oscilando alrededor de 300 K.

![Estabilización térmica y energética](mem_tex/figures/preview_thermo_stabilization.png)

*[PDF original](mem_tex/figures/thermo_stabilization.pdf)*

### 3.3 Validación estructural

Las RDF se calcularon con `compute rdf` y se promediaron sobre la trayectoria de equilibrado. Las posiciones de los primeros máximos son:

| Par | Primera distancia | Interpretación |
|---|---:|---|
| Si–O | 1.61 Å | enlace Si–O en el tetraedro |
| O–O | 2.63 Å | oxígenos del mismo tetraedro / vecinos |
| Si–Si | 3.08 Å | puentes Si–O–Si |

![Funciones de distribución radial](mem_tex/figures/rdf_subplots.png)

Estos valores coinciden con la literatura y validan tanto la implementación del potencial BKS como la relajación de la red.

---

## 4. Resultados

### 4.1 Perfiles de temperatura

El perfil evoluciona hasta un estado estacionario con un máximo central y dos regiones lineales a cada lado. En la figura se muestra el caso representativo `3 × 3 × 8` (`L = 5.7 nm`).

![Perfil térmico en función del tiempo](mem_tex/figures/preview_temperature_profile_L8.png)

*[PDF original](mem_tex/figures/temperature_profile_L8.pdf)*

El ajuste sobre los bloques promediados se realiza en las dos ventanas difusivas descritas arriba.

![Ajustes lineales del perfil](mem_tex/figures/preview_profile_300K_56A.png)

*[PDF original](mem_tex/figures/profile_300K_56A.pdf)*

### 4.2 Conductividad frente a espesor

Los valores se obtienen con el mismo flujo `J` calculado de `f_MP` y el gradiente medio de cada bloque. La incertidumbre mostrada es el error estándar de la media de los tres bloques.

| n | L (nm) | k (W·m⁻¹·K⁻¹) |
|---:|---:|---:|
| 4 | 2.85 | 1.53 ± 0.21 |
| 6 | 4.27 | 1.70 ± 0.23 |
| 8 | 5.70 | 2.27 ± 0.16 |
| 10 | 7.12 | 2.53 ± 0.25 |
| 12 | 8.54 | 2.61 ± 0.45 |

![Conductividad frente a espesor](mem_tex/figures/preview_rnemd_k_vs_thickness.png)

*[PDF original](mem_tex/figures/rnemd_k_vs_thickness.pdf)*

El aumento sistemático de `k` con `L` refleja efectos de tamaño finito: en las celdas pequeñas una parte del transporte es cuasi-balístico, por lo que la ley de Fourier subestima la conductividad del material infinito.

### 4.3 Extrapolación a celda infinita

![Extrapolación de Schelling](mem_tex/figures/preview_bulk_extrapolation.png)

*[PDF original](mem_tex/figures/bulk_extrapolation.pdf)*

El ajuste ponderado de `1/k` frente a `1/L` produce:

- `k∞ = 4.69 ± 0.87 W·m⁻¹·K⁻¹` (incertidumbre relativa ≈ 18.5 %);
- `λ = 3.12 ± 0.77 nm` (incertidumbre relativa ≈ 24.7 %).

### 4.4 Discusión

El valor obtenido es claramente superior al de la sílice amorfa a temperatura ambiente (~1.4 W·m⁻¹·K⁻¹), coherente con el orden cristalino de la celda simulada. Queda por debajo del intervalo experimental típico de monocristales de alta calidad (≈ 6–12 W·m⁻¹·K⁻¹ a 300 K, según orientación). Las causas plausibles son:

- tamaño finito y dispersión en los focos de intercambio;
- número fijo de capas y *chunks* al crecer `L`, que degrada la relación señal/ruido;
- tiempo finito de producción y sensibilidad de la regresión lineal;
- parametrización del potencial BKS, no optimizada específicamente para transporte térmico;
- transformación afín de la celda trigonal original y posible tensión residual;
- suposición de linealidad en la extrapolación de Schelling.

Con `λ ≈ 3.12 nm`, una simulación directa libre de efectos balísticos requeriría del orden de `L ≫ 10λ` (~30 nm), mucho más costosa que el esquema adoptado.

---

## 5. Organización del repositorio

```text
.
├── README.md                         este documento
├── requirements.txt                  dependencias del postprocesado
├── mem_tex/
│   ├── main.tex / main.pdf            memoria del trabajo
│   ├── bibliografia.bib               referencias
│   ├── template.cls                   plantilla LaTeX
│   └── figures/                       figuras vectoriales y vistas previas PNG
├── src/
│   ├── lammps/
│   │   └── rnemd.in                   entrada LAMMPS parametrizada por -var data_file
│   ├── lmmps_scripts/
│   │   ├── build_silica.lmp           script exploratorio Green–Kubo
│   │   └── silica334.data             celda del ensayo inicial
│   ├── run_33n_300/
│   │   ├── build_silica.lmp           entrada rNEMD usada en cada caso
│   │   ├── silicaNNN.data             celda atómica generada con OVITO
│   │   ├── log.lammps / run.log       salidas termodinámicas
│   │   ├── temp_profile.dat           perfil de temperatura promediado
│   │   ├── hcacf.dat                  autocorrelación del ensayo Green–Kubo
│   │   └── dump.equil.lammpstrj       trayectoria de equilibrado (no versionada)
│   ├── postprocess/
│   │   ├── postprocess.py             análisis y generación de figuras
│   │   └── data_extracted.csv         tabla termodinámica extraída (generada)
│   ├── run_batch.sh                   lanzador histórico por lotes
│   └── run_local.sh                   lanzador local con MPI
├── log.lammps                         log inicial / de referencia
└── tmp/                                figuras auxiliares
```

Los archivos `build_silica.lmp` dentro de `run_33n_300/` se conservan sin cambios por trazabilidad; difieren únicamente en la línea `read_data`. Para simulaciones nuevas se recomienda la plantilla única `src/lammps/rnemd.in`, que permite seleccionar el archivo de datos desde la línea de comandos.

---

## 6. Reproducción

### 6.1 Dependencias

La simulación requiere LAMMPS compilado con MPI y PPPM. El análisis requiere Python 3 y:

```bash
python3 -m pip install -r requirements.txt
```

### 6.2 Ejecutar una simulación nueva

Desde un directorio de trabajo limpio, colocando allí el archivo `.data` deseado:

```bash
REPO=/ruta/a/pec_final
mkdir -p "$REPO/run_replica_338"
cp "$REPO/src/run_338_300/silica338.data" "$REPO/run_replica_338/"
cd "$REPO/run_replica_338"
mpirun -np 8 lmp -in "$REPO/src/lammps/rnemd.in" -var data_file silica338.data
```

La plantilla define `silica338.data` como valor por defecto, pero `-var data_file ...` lo sustituye, tal como permite LAMMPS para variables de tipo `index`.

Para repetir exactamente una corrida histórica también puede ejecutarse el fichero original:

```bash
cd src/run_338_300
mpirun -np 8 lmp -in build_silica.lmp
```

Los scripts `src/run_batch.sh` y `src/run_local.sh` automatizan varios casos y asumen que `lmp` está en `PATH`.

### 6.3 Postprocesado

```bash
python3 src/postprocess/postprocess.py
```

El script es independiente del directorio desde el que se invoque. Lee los logs y perfiles de `src/run_33*_300/`, calcula las conductividades y reescribe:

- `src/postprocess/data_extracted.csv`;
- las figuras de `mem_tex/figures/`: `thermo_stabilization.pdf`, `rdf_subplots.png`, `plot_debug_*.png`, `temperature_profile_L8.pdf`, `profile_300K_*A.pdf`, `rnemd_k_vs_thickness.pdf` y `bulk_extrapolation.pdf`.

Los caso incluidos en el ajuste final son `n = 4, 6, 8, 10, 12`. El caso `n = 14` queda fuera por la mayor incertidumbre discutida en la memoria.

### 6.4 Convenciones numéricas

- Energía: 1 kcal/mol = `4184 / N_A` J.
- Longitud: 1 Å = `10⁻¹⁰` m.
- Flujo: `J = ΔE / (2 A Δt)`; `ΔE` se toma de `f_MP` descartando el 20 % inicial de muestras para asegurar régimen estacionario.
- Gradiente: media de las pendientes absolutas de los ajustes izquierdo y derecho, convertida de K/Å a K/m.
- Error de `k`: error estándar de la media de los tres bloques temporales.
- Error de la extrapolación: propagación de `δ(1/k) = δk/k²` en la regresión ponderada.

---

## 7. Limitaciones y trabajo futuro

- Ampliar a longitudes de 20–30 nm o más para reducir el régimen cuasi-balístico.
- Adaptar dinámicamente el número de capas y *chunks* al tamaño de la supercelda.
- Incrementar el tiempo de producción y usar semillas independientes para mejorar la estadística.
- Contrastar BKS con potenciales más modernos y repetir el análisis con Green–Kubo y otros esquemas NEMD.
- Verificar la linealidad de la extrapolación con superceldas adicionales.

---

## 8. Referencias

- van Beest, Kramer & van Santen (1990), *Phys. Rev. Lett.* 64, 1955. [doi:10.1103/PhysRevLett.64.1955](https://doi.org/10.1103/PhysRevLett.64.1955)
- Müller-Plathe (1997), *J. Chem. Phys.* 106, 6082. [doi:10.1063/1.473271](https://doi.org/10.1063/1.473271)
- Volz & Chen (2000), *Phys. Rev. B* 61, 2651. [doi:10.1103/PhysRevB.61.2651](https://doi.org/10.1103/PhysRevB.61.2651)
- Schelling, Phillpot & Keblinski (2002), *Phys. Rev. B* 65, 144306. [doi:10.1103/PhysRevB.65.144306](https://doi.org/10.1103/PhysRevB.65.144306)
- McGaughey & Kaviany (2004), *Int. J. Heat Mass Transfer* 47, 1783. [doi:10.1016/j.ijheatmasstransfer.2003.11.002](https://doi.org/10.1016/j.ijheatmasstransfer.2003.11.002)
- Huang et al. (2009), *Physica B* 404, 1790. [doi:10.1016/j.physb.2009.02.022](https://doi.org/10.1016/j.physb.2009.02.022)
- Pamungkas et al. (2011), *J. Appl. Phys.* 110, 054303. [doi:10.1063/1.3632968](https://doi.org/10.1063/1.3632968)
- Allen & Tildesley (2017), *Computer Simulation of Liquids*, 2ª ed., Oxford University Press.

La lista completa, incluidas las referencias citadas en la memoria pero no detalladas aquí, está en [`mem_tex/bibliografia.bib`](mem_tex/bibliografia.bib).

---

**Autor:** Álvaro Cortina Piedra  
**Contexto:** Trabajo final de Fenómenos de Transporte, Universidad Nacional de Educación a Distancia (UNED).
