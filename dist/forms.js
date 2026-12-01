(() => {
  const forms = [...document.querySelectorAll('form[data-office-form]')];
  if (!forms.length) return;
  const endpoint = document.querySelector('meta[name="office-forms-url"]')?.content || '/api/forms';
  const mailbox = 'kantoor@deleenheer.be';
  const maxFileSize = 4 * 1024 * 1024;
  let delivery = 'email';

  function mode(form) {
    const application = form.dataset.officeForm === 'application';
    const manual = delivery === 'email';
    const files = form.querySelector('[data-form-files]');
    if (files) {
      files.hidden = manual;
      files.querySelectorAll('input[type="file"]').forEach(field => { field.disabled = manual; });
    }
    form.querySelector('[data-form-note]').textContent = manual
      ? application ? 'Uw e-mailprogramma opent met uw gegevens. Voeg daar uw cv en motivatiebrief toe en verstuur uw sollicitatie.' : 'Uw e-mailprogramma opent met uw bericht. U kunt het daar nalezen en versturen.'
      : delivery === 'capture' ? 'Lokaal voorbeeld. Een testbericht wordt alleen op deze computer bewaard.'
        : application ? 'Bezorg ons uw cv en motivatiebrief als pdf (max. 4 MB per bestand).' : 'Uw bericht wordt naar ons kantoor gestuurd.';
    const button = form.querySelector('[type="submit"]');
    button.textContent = manual ? 'Open e-mailbericht' : application ? 'Verstuur sollicitatie' : 'Verstuur bericht';
    button.disabled = false;
  }

  function prepareEmail(data, application) {
    const subject = application ? 'Sollicitatie – ' + data.get('role') : 'Contact – ' + data.get('topic');
    const body = application
      ? 'Beste De Leenheer & C°,\n\nIk solliciteer voor ' + data.get('role') + '.\n\n' + data.get('firstName') + ' ' + data.get('lastName') + '\n' + data.get('email') + '\n' + data.get('phone')
      : data.get('message') + '\n\n' + [data.get('name'), data.get('company'), data.get('email')].filter(Boolean).join('\n');
    window.location.href = 'mailto:' + mailbox + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
  }

  for (const form of forms) {
    mode(form);
    form.addEventListener('submit', async event => {
      event.preventDefault();
      const button = form.querySelector('[type="submit"]');
      if (button.disabled) return;
      const application = form.dataset.officeForm === 'application';
      const data = new FormData(form);
      const status = form.querySelector('[data-form-status]');
      status.hidden = false;
      if (delivery === 'email') {
        prepareEmail(data, application);
        status.textContent = application ? 'Voeg uw cv en motivatiebrief toe aan de e-mail en klik op verzenden. Opent er niets? Mail naar ' + mailbox + '.' : 'Verstuur uw bericht vanuit uw e-mailprogramma. Opent er niets? Mail naar ' + mailbox + '.';
        return;
      }
      for (const input of form.querySelectorAll('input[type="file"]')) {
        const file = input.files[0];
        if (!file || !file.size || file.size > maxFileSize || !file.name.toLowerCase().endsWith('.pdf')) {
          status.textContent = 'Kies voor elk document een pdf-bestand van maximaal 4 MB.';
          input.focus();
          return;
        }
      }
      data.set('kind', form.dataset.officeForm);
      button.disabled = true;
      status.textContent = 'Even geduld…';
      try {
        const response = await fetch(endpoint, { method: 'POST', body: data, headers: { 'X-Office-Form': '1' }, credentials: 'omit', redirect: 'error' });
        const result = await response.json();
        if (response.ok && result.accepted === true) {
          form.reset();
          status.textContent = delivery === 'capture' ? 'Testbericht lokaal bewaard.' : application ? 'Bedankt voor uw sollicitatie. We nemen contact met u op.' : 'Bedankt voor uw bericht. We nemen contact met u op.';
        } else {
          status.textContent = result.error || 'Verzenden is niet gelukt. Mail naar ' + mailbox + '.';
        }
      } catch {
        status.textContent = 'We konden de verzending niet bevestigen. Uw gegevens staan nog in het formulier. U kunt ons ook bereiken via ' + mailbox + '.';
      } finally {
        button.disabled = false;
      }
    });
  }

  if (location.protocol === 'file:' || (location.hostname.endsWith('.github.io') && endpoint === '/api/forms')) return;
  fetch(endpoint, { credentials: 'omit', redirect: 'error' })
    .then(response => response.ok ? response.json() : null)
    .then(result => {
      if (result?.service === 'deleenheer-forms' && ['office', 'capture'].includes(result.delivery)) {
        delivery = result.delivery;
        forms.forEach(mode);
      }
    }).catch(() => {});
})();
