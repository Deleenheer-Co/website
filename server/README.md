# Contact, sollicitaties en sectornieuws

De statische site op GitHub Pages opent een e-mailconcept. Een sollicitant voegt in het e-mailprogramma het cv en de motivatiebrief toe. De site stuurt in deze modus geen gegevens of bijlagen door.

## Lokaal testen

Start met Python 3.10 of hoger en Make vanuit de projectmap.

```sh
make dev
```

Open de getoonde URL. Deze preview bedient de site, het nieuws en de formulieren samen en ververst de pagina automatisch wanneer een bestand in `dist/` wijzigt. Berichten komen als `.eml` in een tijdelijke privémap op deze computer. De server toont het pad bij het starten en verwijdert de map bij normaal afsluiten. Gebruik fictieve testgegevens.

```sh
make test
```

## Live sectornieuws

Routeer `GET /api/sectornieuws` naar de productie-WSGI-toepassing `forms:application` in `server/`. De server heeft toegang tot WebWin via HTTPS nodig en verwerkt de brongegevens alleen in het geheugen voor de duur van de aanvraag.

Bij elk bezoek aan de homepage vraagt de browser `/api/sectornieuws?pagina=1&limiet=2` op. In het nieuwsoverzicht vraagt de browser bij het openen en bij elke paginawissel de gekozen pagina op, bijvoorbeeld `/api/sectornieuws?pagina=2`. Voor beide weergaven haalt de server de titels en datums uit de gevraagde WebWin-lijst en het fotoadres uit de `og:image`-metadata in de HTML-head van elk getoond bronartikel, voor zover beschikbaar.

Een titel opent `artikel.html?artikel=<slug>` op de eigen website. Pas bij het openen van die pagina vraagt de browser via `/api/sectornieuws?artikel=<slug>` de volledige tekst van dat ene artikel op.

Bij hosting op dezelfde oorsprong werkt het standaardpad. Voor de statische GitHub Pages-site of een andere aparte host zet je het eigen API-adres in de `<head>` van `dist/index.html`, `dist/sectornieuws.html` en `dist/artikel.html`. Vervang `HOST` door de hostnaam van de bereikbare HTTPS-service.

```html
<meta name="office-news-url" content="https://HOST/api/sectornieuws">
```

Controleer vanaf de gepubliceerde website of de browser de nieuwskaarten, de volgende overzichtspagina en het geopende artikel kan ophalen.

## Rechtstreekse bezorging

Serveer `forms:application` vanuit `server/` via een productie-WSGI-server op infrastructuur van het kantoor. Routeer `/api/forms` via HTTPS naar die toepassing. Configureer de lokale `/usr/sbin/sendmail` met een werkend relay voor `kantoor@deleenheer.be`. De relay ontvangt de berichten met dat adres als afzender en bestemmeling, en het adres van de bezoeker als Reply-To. De aanvraag wordt bevestigd zodra de lokale maildienst het bericht aanvaardt. Beperk het aantal inzendingen per IP op de proxy en stel een limiet van 9 MiB in per request. Laat formulierinhoud en bijlagen buiten de proxylogs.

Vanaf dezelfde oorsprong ontdekt de website `/api/forms` automatisch. Om GitHub Pages met een apart door het kantoor beheerd HTTPS-eindpunt te verbinden, stel in de HTML-head `<meta name="office-forms-url" content="https://HOST-VAN-HET-KANTOOR/api/forms">` in met de werkelijke hostnaam. De toegestane browseroorsprongen staan in `ORIGINS` in `forms.py`. Controleer de bezorging met het kantoor voor ingebruikname. Een gewone statische server kan geen directe bezorging verzorgen.
