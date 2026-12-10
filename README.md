# De Leenheer & C°

Een snelle, responsieve website op één doorlopende pagina voor De Leenheer & C°, een familiaal accountancykantoor in Roeselare.

## Lokaal ontwikkelen

Start vanuit de projectmap met Python 3.10 of hoger en Make.

```sh
make dev
```

Open http://127.0.0.1:4176. Het commando voert de servertests uit en start de lokale website met haar API. Na wijzigingen in `dist/` ververst de pagina automatisch. Herstart de server na wijzigingen in `server/`.

Met `Ctrl+C` stop je de server. Kies een andere poort met `make dev PORT=4180`, of voer alleen de tests uit met `make test`.

## Website

De homepage toont de groepsfoto AFF_3935 uit de shoot van AF-Fotografie. De navigatie volgt Expertise, Ons verhaal, Team, Inzichten, Vacatures en Contact. Teamleden hebben een uitklapbaar profiel. Johan wordt vermeld bij het team en bij zijn publicatie met Pascale.

De foto's uit de selectie van het kantoor staan als verkleinde JPEG-bestanden in `dist/assets/`. De [serverhandleiding](server/README.md) beschrijft de verwerking van sollicitaties.
De interactieve kaart laadt wanneer de bezoeker ze opent. Bij elk bezoek toont de homepage de twee nieuwste artikels van WebWin. Het [overzicht met sectornieuws](dist/sectornieuws.html) haalt bij het openen en bij elke paginawissel de gekozen pagina op. Voor elke zichtbare nieuwskaart leest het eigen nieuwseindpunt het adres van de foto uit de HTML-head van het bronartikel, als die foto beschikbaar is.

Wie een titel aanklikt, leest het artikel op de website van De Leenheer. Bij het openen van de artikelpagina vraagt de site de volledige tekst afzonderlijk op. De pagina gebruikt zelf geen bezoekersanalyse.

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

De workflow `.github/workflows/pages.yml` publiceert wijzigingen aan `dist/` op `main` naar [de GitHub Pages-website](https://deleenheer-co.github.io/website/). De configuratie van de eerdere Sites-preview staat in `.openai/hosting.json`. De vacaturepagina’s versturen sollicitaties via FormSubmit.app op zowel lokale als statische hosting. Zie de [serverhandleiding](server/README.md) voor het formulierdashboard.

Op een eigen webserver gebruikt de site standaard `/api/sectornieuws` op dezelfde host. GitHub Pages bedient alleen de statische website. Voor live nieuws op Pages is een apart, bereikbaar HTTPS-eindpunt nodig. Stel het adres in via `office-news-url` op de homepage, het nieuwsoverzicht en de artikelpagina. De [serverhandleiding](server/README.md#live-sectornieuws) beschrijft de configuratie.
