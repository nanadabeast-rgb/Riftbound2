# Fabrique le zip à partager : bash web/node/archive.sh DOSSIER_DE_LA_PAGE DOSSIER_DE_SORTIE
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); N=riftbound-contre-claude; mkdir -p "$2"; O=$(mktemp -d)/$N; mkdir -p "$O/source"
cp -r "$1" "$O/page"; for k in 0 1 2 3 4 5; do echo '[]' > "$O/page/images$k.json"; done
cd "$R"; cp -r riftbound data tools tests web "$O/source/"
mv "$O/source/web/node/"*.mjs "$O/source/web/node/LISEZMOI.md" "$O/"; rm -r "$O/source/web/node"
find "$O" -name __pycache__ -prune -exec rm -r {} +
cd "$O/.."; rm -f "$2/$N.zip"; zip -qr9 "$2/$N.zip" $N; ls -l "$2/$N.zip"
