# Contact en sollicitaties

De statische site op GitHub Pages opent een e-mailconcept. Een sollicitant voegt in het e-mailprogramma het cv en de motivatiebrief toe. De site stuurt in deze modus geen gegevens of bijlagen door.

## Lokaal testen

Start met Python 3.10 of hoger en Make vanuit de projectmap.

```sh
make dev
```

Open de getoonde URL. Deze preview bedient de site en de formulieren samen en ververst de pagina automatisch wanneer een bestand in `dist/` wijzigt. Berichten komen als `.eml` in een tijdelijke privémap op deze computer. De server toont het pad bij het starten en verwijdert de map bij normaal afsluiten. Gebruik fictieve testgegevens.

```sh
make test
```

## Rechtstreekse bezorging

Serveer `forms:application` vanuit `server/` via een productie-WSGI-server op infrastructuur van het kantoor. Routeer `/api/forms` via HTTPS naar die toepassing. Configureer de lokale `/usr/sbin/sendmail` met een werkend relay voor `kantoor@deleenheer.be`. De relay ontvangt de berichten met dat adres als afzender en bestemmeling, en het adres van de bezoeker als Reply-To. De aanvraag wordt bevestigd zodra de lokale maildienst het bericht aanvaardt. Beperk het aantal inzendingen per IP op de proxy en stel een limiet van 9 MiB in per request. Laat formulierinhoud en bijlagen buiten de proxylogs.

Vanaf dezelfde oorsprong ontdekt de website `/api/forms` automatisch. Om GitHub Pages met een apart door het kantoor beheerd HTTPS-eindpunt te verbinden, stel in de HTML-head `<meta name="office-forms-url" content="https://HOST-VAN-HET-KANTOOR/api/forms">` in met de werkelijke hostnaam. De toegestane browseroorsprongen staan in `ORIGINS` in `forms.py`. Controleer de bezorging met het kantoor voor ingebruikname. Een gewone statische server kan geen directe bezorging verzorgen.
