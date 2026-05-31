#!/bin/bash

###########################################
##        CONFIGURACION LOCAL            ##
###########################################

# Número de procesos MPI
MPI_PROCS=8

# Número de hilos OpenMP por proceso
OMP_THREADS=1

# Directorio base
BASE="$(pwd)"

# Simulaciones a ejecutar
DIRS=(
  run_334_300
  run_336_300
)

###########################################
##      OPTIMIZACION CPU / TERMICA       ##
###########################################

# Evita oversubscription
export OMP_NUM_THREADS=$OMP_THREADS

# Binding más estable para Ryzen/Intel
export OMP_PROC_BIND=true
export OMP_PLACES=cores

# FFTW / OpenMPI
export OMPI_MCA_btl=self,tcp

# Prioridad ligeramente reducida
renice +5 $$ >/dev/null 2>&1

###########################################
##           INICIO DEL BATCH            ##
###########################################

echo "========================================"
echo "INICIO DEL BATCH LOCAL"
echo "TIME: $(date)"
echo "HOSTNAME: $(cat /etc/hostname)"
echo "MPI_PROCS=$MPI_PROCS"
echo "OMP_THREADS=$OMP_THREADS"
echo "========================================"

for DIR in "${DIRS[@]}"; do

  echo "========================================"
  echo "INICIO: $DIR"
  echo "TIME: $(date)"
  echo "========================================"

  cd "$BASE/$DIR"

  echo "PWD: $(pwd)"
  ls -lh

  echo "RUNNING LAMMPS..."

  mpirun --use-hwthread-cpus -np $MPI_PROCS \
    lmp -in build_silica.lmp | tee run.log

  if [ ${PIPESTATUS[0]} -ne 0 ]; then
    echo "ERROR en $DIR"
    exit 1
  fi

  echo "FIN: $DIR"
  echo "TIME: $(date)"

  cd "$BASE"
done

echo "========================================"
echo "TODAS LAS SIMULACIONES FINALIZADAS"
echo "TIME: $(date)"
echo "========================================"
