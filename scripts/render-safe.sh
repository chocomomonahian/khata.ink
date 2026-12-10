#!/bin/sh
# Render the story film without taking the Mac down.
#   sh scripts/render-safe.sh            (from the project root; resumes, skips finished frames)
# - Blender runs at low priority and in tiles, with textures capped at 2K.
# - A guard checks memory every 5 s: below 12 % free it pauses Blender, above 22 % it resumes.
# - It also pauses on battery below 10 %, and resumes once the charger is in.
# - When every frame exists, the film is encoded for the site.
cd "$(dirname "$0")/.." || exit 1
LOG=blender/out/render-safe.log
BL=/Applications/Blender.app/Contents/MacOS/Blender
echo "$(date '+%H:%M') start, $(ls blender/out/story | wc -l | tr -d ' ') frames done" >> $LOG
nice -n 15 caffeinate -i $BL --background --python blender/build_story.py -- --res 1080 --samples 44 > blender/out/story_render.log 2>&1 &
PID=$!
paused=0
while kill -0 $PID 2>/dev/null; do
  free=$(memory_pressure | awk -F': ' '/free percentage/ {gsub("%","",$2); print $2}')
  batt=$(pmset -g batt | grep -o '[0-9]*%' | tr -d '%')
  charging=$(pmset -g batt | grep -c "AC Power")
  want=$paused
  if [ "$free" -lt 12 ] || { [ "$batt" -lt 10 ] && [ "$charging" -eq 0 ]; }; then want=1
  elif [ "$free" -gt 22 ] && { [ "$batt" -ge 10 ] || [ "$charging" -eq 1 ]; }; then want=0; fi
  if [ $want -ne $paused ]; then
    if [ $want -eq 1 ]; then kill -STOP $PID; else kill -CONT $PID; fi
    paused=$want
    echo "$(date '+%H:%M') $( [ $paused -eq 1 ] && echo paused || echo resumed ): ${free}% memory free, battery ${batt}%" >> $LOG
  fi
  sleep 5
done
n=$(ls blender/out/story | wc -l | tr -d ' ')
echo "$(date '+%H:%M') blender exited, $n frames" >> $LOG
[ "$n" = "900" ] && node scripts/encode-film.mjs >> $LOG 2>&1
