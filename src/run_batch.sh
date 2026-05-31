#!/bin/bash

# Iterar sobre todos los directorios que empiezan por run_33
for dir in run_33*_300/; do
  # Eliminar la barra final para comparar el nombre
  dirname=${dir%/}

  # Excluir el que ya tienes terminado
  if [ "$dirname" == "run_336_300" ]; then
    echo "Saltando $dirname (ya completado)."
    continue
  fi

  echo "=========================================="
  echo "Iniciando simulación en: $dirname"
  echo "=========================================="

  cd "$dirname"

  # Ejecutar LAMMPS con 8 hilos
  # Ajusta 'lmp' por el nombre de tu ejecutable si es diferente (ej: lmp_mpi)
  mpirun -np 8 lmp -in build_silica.lmp

  cd ..
done

echo "Todas las simulaciones han finalizado."
