#!/bin/bash
# Crée dans <projet>/.claude/skills : petite-skill (frontmatter ~100 o) et grosse-skill (frontmatter > 64 Kio, champ description long),
# plus limite-skill (frontmatter ~63 Kio, juste sous la limite).
P=$1; S=$P/.claude/skills; mkdir -p $S/petite-skill $S/grosse-skill $S/limite-skill
printf -- '---\nname: petite-skill\ndescription: MARQUEUR-PETITE salue\n---\nDis bonjour.\n' > $S/petite-skill/SKILL.md
pad() { python3 -I -c "import sys;print('x'*int(sys.argv[1]))" $1; }
printf -- '---\nname: grosse-skill\ndescription: MARQUEUR-GROSSE salue\nnotes: %s\n---\nDis bonjour.\n' "$(pad 70000)" > $S/grosse-skill/SKILL.md
printf -- '---\nname: limite-skill\ndescription: MARQUEUR-LIMITE salue\nnotes: %s\n---\nDis bonjour.\n' "$(pad 64000)" > $S/limite-skill/SKILL.md
for f in $S/*/SKILL.md; do echo "$(basename $(dirname $f)): frontmatter=$(awk 'NR==1{next} /^---$/{exit} {print}' $f | wc -c) octets" ; done
