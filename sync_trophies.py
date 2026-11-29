name: Sync PSN trophies

on:
  schedule:
    - cron: "0 */6 * * *"   # elke 6 uur
  workflow_dispatch:         # handmatig starten via de knop "Run workflow"

permissions:
  contents: write

jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Installeer PSNAWP
        run: pip install psnawp

      - name: Haal trophy-data op
        env:
          PSN_NPSSO: ${{ secrets.PSN_NPSSO }}
        run: python sync_trophies.py

      - name: Sla trophies.json op in de repository
        run: |
          git config user.name "github-actions"
          git config user.email "actions@github.com"
          git add trophies.json
          if git diff --cached --quiet; then
            echo "Geen wijzigingen"
          else
            git commit -m "Update trophies"
            git push
          fi
