# De Leenheer & C°

Een snelle, responsieve website op één doorlopende pagina voor De Leenheer & C°, een familiaal accountancykantoor in Roeselare.

## Lokaal ontwikkelen

Start vanuit de projectmap met Python 3.10 of hoger en Make.

```sh
make dev
```

Open http://127.0.0.1:4176. Het commando voert eerst de formuliertests uit en start daarna de lokale server. Bewerk de bestanden in `dist/` en ververs de pagina om je wijzigingen te zien. Herstart de server na wijzigingen aan `server/forms.py`.

Testberichten komen als `.eml` in de tijdelijke map die de server bij het opstarten toont. Met `Ctrl+C` stop je de server en wordt die map opgeruimd. Kies een andere poort met `make dev PORT=4180`, of voer alleen de tests uit met `make test`.

## Website

De homepage toont de groepsfoto AFF_3935 uit de shoot van AF-Fotografie. De navigatie volgt Expertise, Ons verhaal, Team, Inzichten, Vacatures en Contact. Teamleden hebben een uitklapbaar profiel. Johan wordt vermeld bij het team en bij zijn publicatie met Pascale.

De foto's uit de selectie van het kantoor staan als verkleinde JPEG-bestanden in `dist/assets/`. De [serverhandleiding](server/README.md) beschrijft de bezorging van contactberichten en sollicitaties met bijlagen.
De interactieve kaart en het sectornieuws laden pas wanneer de bezoeker ze opent. De pagina gebruikt zelf geen bezoekersanalyse.

## Versies vergelijken

Elk teamlid heeft één portret. De persoon blijft in kleur tegen een achtergrond in grijswaarden. Ook de achtergrond krijgt kleur bij aanwijzen, bij toetsenbordfocus of zolang het profiel openstaat.

Voeg een of meer opties toe aan de preview-URL om de teamportretten, vacaturebeelden of volgorde van de secties te vergelijken.

| Optie | Wijziging |
|---|---|
| `?portret=grijs-bij-hover#team` | Toont het volledige portret in kleur. Bij aanwijzen, bij toetsenbordfocus of zolang het profiel openstaat wordt de hele foto grijs. |
| `?dossierfoto=3579#vacatures` | Toont het alternatieve beeld voor dossierbeheerder. |
| `?vacaturebeeld=uit#vacatures` | Toont beide vacatures zonder foto's. |
| `?volgorde=verhaal-eerst` | Plaatst Ons verhaal voor Expertise, ook in de navigatie. |

## Bronnen

De huisstijl, bestaande profielen en kantoorinformatie komen van [de oorspronkelijke website](https://www.deleenheer.be/). De roltitels en fotokeuzes volgen de bespreking en de mails van het kantoor van 18 en 22 november 2026. De tekst voor dossierbeheerder volgt ook [de vacature van het kantoor](https://be.linkedin.com/jobs/view/dossierbeheerder-accountant-at-de-leenheer-c%C2%B0-4493351954). De omslag bij de publicatie komt uit de [bibliotheekcatalogus van Balie Gent](https://catbibjugt.be/publicatie/het-familiebedrijf-de-overdracht-2020/).

## Hosting

De workflow `.github/workflows/pages.yml` publiceert wijzigingen aan `dist/` op `main` naar [de GitHub Pages-website](https://deleenheer-co.github.io/website/). De configuratie van de eerdere Sites-preview staat in `.openai/hosting.json`. De lokale ontwikkelserver gebruikt testmail. Voor rechtstreekse bezorging op de publieke site is het [formulier-eindpunt van het kantoor](server/README.md) nodig.
