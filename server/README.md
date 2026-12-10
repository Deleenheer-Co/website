# Sollicitaties en sectornieuws

Beide vacaturepagina’s sturen het formulier, het cv en de eventuele motivatiebrief rechtstreeks naar het gedeelde FormSubmit.app-eindpunt in hun HTML-formulieractie. De pagina toont een bevestiging zodra de dienst een ontvangstnummer teruggeeft. Bestanden en meldingen beheer je in het [formulierdashboard](https://formsubmit.app/dashboard/forms/bqjq5htkvq/submissions).

## Lokaal testen

Start met Python 3.10 of hoger en Make vanuit de projectmap.

```sh
make dev
```

Open de getoonde URL. Deze preview bedient de site en het sectornieuws en ververst de pagina automatisch wanneer een bestand in `dist/` wijzigt.

```sh
make test
```

## Live sectornieuws

Routeer `GET /api/sectornieuws` naar de productie-WSGI-toepassing `webwin:news_response` in `server/`. De server heeft toegang tot WebWin via HTTPS nodig en verwerkt de brongegevens alleen in het geheugen voor de duur van de aanvraag.

Bij elk bezoek aan de homepage vraagt de browser `/api/sectornieuws?pagina=1&limiet=2` op. In het nieuwsoverzicht vraagt de browser bij het openen en bij elke paginawissel de gekozen pagina op, bijvoorbeeld `/api/sectornieuws?pagina=2`. Voor beide weergaven haalt de server de titels en datums uit de gevraagde WebWin-lijst en het fotoadres uit de `og:image`-metadata in de HTML-head van elk getoond bronartikel, voor zover beschikbaar.

Een titel opent `artikel.html?artikel=<slug>` op de eigen website. Pas bij het openen van die pagina vraagt de browser via `/api/sectornieuws?artikel=<slug>` de volledige tekst van dat ene artikel op.

Bij hosting op dezelfde oorsprong werkt het standaardpad. Voor de statische GitHub Pages-site of een andere aparte host zet je het eigen API-adres in de `<head>` van `dist/index.html`, `dist/sectornieuws.html` en `dist/artikel.html`. Vervang `HOST` door de hostnaam van de bereikbare HTTPS-service.

```html
<meta name="office-news-url" content="https://HOST/api/sectornieuws">
```

Controleer vanaf de gepubliceerde website of de browser de nieuwskaarten, de volgende overzichtspagina en het geopende artikel kan ophalen.
