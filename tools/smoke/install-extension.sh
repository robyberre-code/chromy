#!/bin/bash
# Install an extension from the Chrome Web Store, accept the prompt, close the confirmation.
# usage: SERIAL=emulator-5560 PKG=app.chromy.android install-extension.sh <name> <id>
# Needs: adb forward tcp:9333 localabstract:chrome_devtools_remote
# confirmation=no only means the final dialog was missed: check that the extension's worker is in /json/list.
ADB=${ADB:-adb}; A="$ADB -s ${SERIAL:-emulator-5560}"; PKG=${PKG:-app.chromy.android}; D=$(dirname "$0"); T=$SECONDS
tap(){ # tap <button text, alternatives separated by |> <max seconds>
  local e=$((SECONDS+$2)) xy; while [ $SECONDS -lt $e ]; do xy=$($A exec-out uiautomator dump /dev/tty 2>/dev/null | grep -oE "text=\"($1)\"[^>]*bounds=\"[^\"]*\"" | head -1 | grep -oE '[0-9]+' | tail -4 | tr '\n' ' ')
  [ -n "$xy" ] && { set -- $xy; $A shell input tap $((($1+$3)/2)) $((($2+$4)/2)); return 0; }; sleep 0.5; done; return 1; }
$A shell "am start -a android.intent.action.VIEW -d https://chromewebstore.google.com/detail/$2 -p $PKG" >/dev/null
r=; for i in $(seq 12); do sleep 1; r=$(node $D/cdp.mjs 9333 "$2" "(()=>{const b=[...document.querySelectorAll('button')].find(b=>/^(add to|aggiungi)/i.test(b.innerText));if(!b||b.disabled)return '';b.click();return b.innerText})()" 2>/dev/null); [ -n "$r" ] && [ "$r" != '""' ] && break; done
tap "Add extension|Aggiungi estensione" 10 && p=yes || p=no; tap "Got it|OK|Ok" 20 && g=yes || g=no
echo "$1: button=$r prompt=$p confirmation=$g ($((SECONDS-T))s)"
