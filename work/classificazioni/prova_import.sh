#!/bin/bash
# Prova dell'import delle classificazioni su una copia del database. Non scrive nel repo.
# I CSV: cartella più recente di rawdata/classificazioni/, oppure quella indicata in CLASSIFICAZIONI.
# Per gli investitori, se nella stessa cartella ci sono, usa enti-pubblici.csv (--integrazioni) ed esclusi.csv (--esclusi).
# Uso: bash work/classificazioni/prova_import.sh CARTELLA_FUORI_DAL_REPO
set -euo pipefail; Q=$(cd "$(dirname "$0")" && pwd); S=$(mkdir -p "$1" && cd "$1" && pwd)
R=$(python3 -c "import sys;sys.path.insert(0,'$Q');import dati;print(dati.RADICE)"); C=$(python3 -c "import sys;sys.path.insert(0,'$Q');import dati;print(dati.cartella_csv())")
I=$R/scripts/import_classifications.py; D=$S/docs/data/database.json
mkdir -p "$S/scripts" "$S/docs/data" "$S/work"; cp "$R/docs/data/database.json" "$D"; cp "$R/work/qid-rimessi-noti.json" "$S/work/"; cp "$R"/scripts/{validate,build_chat_index}.py "$S/scripts/"
giro() { local c=$1 f=$2; shift 2; local o=(--campo "$c" --csv "$C/$f.csv" --db "$D" --author "prova" --criterio "Test criterion.")
  python3 "$I" "${o[@]}" "$@" --rapporto "$S/rapporto-$n-$c.txt"
  python3 "$I" "${o[@]}" "$@" --apply --rapporto-md5 "$(md5sum <"$S/rapporto-$n-$c.txt" | cut -d' ' -f1)" | tail -1; }
X=(); [ -f "$C/enti-pubblici.csv" ] && X+=(--integrazioni "$C/enti-pubblici.csv"); [ -f "$C/esclusi.csv" ] && X+=(--esclusi "$C/esclusi.csv")
for n in primo secondo; do echo "== $n giro"; giro investor_category investitori "${X[@]}"; giro defence_tech aziende; [ $n = primo ] && M=$(md5sum <"$D"); done
[ "$M" = "$(md5sum <"$D")" ] || { echo "ERRORE: il secondo giro ha cambiato il file"; exit 1; }
echo "secondo giro: file identico"
echo "== validate.py"; python3 "$S/scripts/validate.py" | grep -E "^VALIDATION"
echo "== check_b3_branch.py"; (cd "$R" && python3 -I scripts/check_b3_branch.py --db "$D" --base-file docs/data/database.json) | tail -1
python3 - <<P
import importlib.util
def ix(r):
    s=importlib.util.spec_from_file_location('b',r+'/scripts/build_chat_index.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.costruisci()
print('indice MARLA identico prima e dopo:',ix('$R')==ix('$S'))
P
