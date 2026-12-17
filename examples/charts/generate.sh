#!/usr/bin/env bash
# meowTeX · regenerates every table and chart of this gallery from data/.
# Run it after editing a data file; main.tex only \input's the results.
#
#   ./generate.sh        Spanish version  (data/    -> generated/)
#   ./generate.sh en     English version  (data/en/ -> generated/en/)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
S=../../scripts

if [[ "${1:-es}" == "en" ]]; then
  L=en; D=data/en; G=generated/en
  T=("Sales by region (thousands of \$)" "Grouped bars" "Stacked bars with values"
     "Horizontal bars (Q4)" "Bars and line: sales against target" "Lines" "Stacked areas"
     "Steps: interest rate" "Lines with error bars" "Histogram" "Box plot by group"
     "Scatter from JSON" "Bubbles: the area is proportional to units sold"
     "Heat map: activity by day and hour" "Pie: browser share (%)"
     "Donut with the total in the middle" "Radar: skills profile")
  W=("Thousands of \$" "Millions of \$" "Month" "Dose (mg)" "Response" "Grade"
     "Temperature (°C)" "Viscosity (mPa·s)" "% of total" "Group A" "Q4" "Error,Placebo error")
else
  L=es; D=data; G=generated
  T=("Ventas por región (miles de €)" "Barras agrupadas" "Barras apiladas con valores"
     "Barras horizontales (T4)" "Barras y línea: ventas frente al objetivo" "Líneas" "Áreas apiladas"
     "Escalones: tipo de interés" "Líneas con barras de error" "Histograma" "Diagrama de caja por grupo"
     "Dispersión desde JSON" "Burbujas: el área es proporcional a las unidades vendidas"
     "Mapa de calor: actividad por día y hora" "Tarta: cuota de navegadores (%)"
     "Rosquilla con el total en el centro" "Radar: perfil de competencias")
  W=("Miles de €" "Millones de €" "Mes" "Dosis (mg)" "Respuesta" "Nota"
     "Temperatura (°C)" "Viscosidad (mPa·s)" "% del total" "Grupo A" "T4" "Error,Error placebo")
fi
mkdir -p "$G"

python3 $S/table.py $D/sales.csv --total --position H --language $L \
  --caption "${T[0]}" --label tab:sales -o $G/sales-table.tex

chart() { local out="$1"; shift; python3 $S/chart.py "$@" --language $L --position H -o "$G/$out.tex"; }

# Comparisons
chart bars       $D/sales.csv --type bars --ylabel "${W[0]}" --caption "${T[1]}" --label fig:bars
chart stacked    $D/sales.csv --type stacked --labels --caption "${T[2]}"
chart hbars      $D/sales.csv --type bars-h --y "${W[10]}" --labels --height "0.4\\linewidth" --caption "${T[3]}"
chart combo      $D/monthly.csv --type combo --ylabel "${W[0]}" --caption "${T[4]}"
# Evolution
chart lines      $D/trend.csv --type lines --ylabel "${W[1]}" --caption "${T[5]}"
chart area       $D/trend.csv --type area --caption "${T[6]}"
chart steps      $D/rates.csv --type steps --xlabel "${W[2]}" --caption "${T[7]}"
chart errors     $D/experiment.csv --type lines --error "${W[11]}" --xlabel "${W[3]}" \
                 --ylabel "${W[4]}" --caption "${T[8]}"
# Distribution
chart histogram  $D/grades.csv --type histogram --y "${W[9]}" --xlabel "${W[5]}" --caption "${T[9]}"
chart boxplot    $D/grades.csv --type boxplot --ylabel "${W[5]}" --caption "${T[10]}"
# Relationships
chart scatter    $D/measurements.json --type scatter --xlabel "${W[6]}" --ylabel "${W[7]}" --caption "${T[11]}"
chart bubble     $D/models.csv --type bubble --caption "${T[12]}"
chart heatmap    $D/activity.csv --type heatmap --caption "${T[13]}"
# Parts of a whole and profiles
chart pie        $D/share.csv --type pie --caption "${T[14]}"
chart donut      $D/share.csv --type donut --center "${W[8]}" --caption "${T[15]}"
chart radar      $D/skills.csv --type radar --caption "${T[16]}"
