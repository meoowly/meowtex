#!/usr/bin/env bash
# meowTeX · regenerates every table and chart of this gallery from data/.
# Run it after editing a data file; main.tex only \input's the results.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
S=../../scripts
G=generated
mkdir -p "$G"

python3 $S/table.py data/sales.csv --total --position H \
  --caption "Ventas por región (miles de €)" --label tab:ventas -o $G/sales-table.tex

chart() { local out="$1"; shift; python3 $S/chart.py "$@" --position H -o "$G/$out.tex"; }

# Comparisons
chart bars       data/sales.csv --type bars --ylabel "Miles de €" --caption "Barras agrupadas" --label fig:barras
chart stacked    data/sales.csv --type stacked --labels --caption "Barras apiladas con valores"
chart hbars      data/sales.csv --type bars-h --y T4 --labels --height "0.4\\linewidth" --caption "Barras horizontales (T4)"
chart combo      data/monthly.csv --type combo --ylabel "Miles de €" --caption "Barras y línea: ventas frente al objetivo"
# Evolution
chart lines      data/trend.csv --type lines --ylabel "Millones de €" --caption "Líneas"
chart area       data/trend.csv --type area --caption "Áreas apiladas"
chart steps      data/rates.csv --type steps --xlabel "Mes" --caption "Escalones: tipo de interés"
chart errors     data/experiment.csv --type lines --error "Error,Error placebo" --xlabel "Dosis (mg)" \
                 --ylabel "Respuesta" --caption "Líneas con barras de error"
# Distribution
chart histogram  data/grades.csv --type histogram --y "Grupo A" --xlabel "Nota" --caption "Histograma"
chart boxplot    data/grades.csv --type boxplot --ylabel "Nota" --caption "Diagrama de caja por grupo"
# Relationships
chart scatter    data/measurements.json --type scatter --xlabel "Temperatura (°C)" \
                 --ylabel "Viscosidad (mPa·s)" --caption "Dispersión desde JSON"
chart bubble     data/models.csv --type bubble --caption "Burbujas: el área es proporcional a las unidades vendidas"
chart heatmap    data/activity.csv --type heatmap --caption "Mapa de calor: actividad por día y hora"
# Parts of a whole and profiles
chart pie        data/share.csv --type pie --caption "Tarta: cuota de navegadores (%)"
chart donut      data/share.csv --type donut --center "% del total" --caption "Rosquilla con el total en el centro"
chart radar      data/skills.csv --type radar --caption "Radar: perfil de competencias"
