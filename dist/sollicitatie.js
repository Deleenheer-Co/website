for (const input of document.querySelectorAll('.vacancy-form input[type="file"]')) {
  const remove = input.closest('.field').querySelector('.remove-attachment');
  const filename = input.closest('.upload-row').querySelector('.upload-filename');
  remove.addEventListener('click', () => {
    input.value = '';
    input.dispatchEvent(new Event('change', { bubbles: true }));
    input.focus();
  });
  input.form.addEventListener('reset', () => {
    filename.textContent = '';
    remove.hidden = true;
    input.setCustomValidity('');
  });
  input.addEventListener('change', () => {
    const file = input.files[0];
    filename.textContent = file?.name || '';
    remove.hidden = !file;
    const valid = !file || (file.size > 0 && file.size <= 4 * 1024 * 1024 && /\.pdf$/i.test(file.name));
    input.setCustomValidity(valid ? '' : 'Kies een pdf-bestand van maximaal 4 MB.');
    updateFieldError(input);
  });
}

const form = document.querySelector('.vacancy-form form');
const submitButton = form.querySelector('[type="submit"]');
const statusNote = form.querySelector('[data-delivery-status]');

const confirmation = document.querySelector('.application-confirmation');
confirmation.querySelector('button').addEventListener('click', () => {
  confirmation.hidden = true;
  form.hidden = false;
  form.elements.firstName.focus();
});

function updateFieldError(input) {
  const hint = document.getElementById(input.id + '-error');
  const message = input.validity.valueMissing
    ? (input.type === 'file' ? 'Voeg je cv toe.' : 'Vul dit veld in.')
    : input.validity.typeMismatch ? 'Vul een geldig e-mailadres in.' : input.validationMessage;
  hint.textContent = message;
  hint.hidden = !message;
  if (message) {
    input.setAttribute('aria-invalid', 'true');
    input.setAttribute('aria-describedby', hint.id);
  } else {
    input.removeAttribute('aria-invalid');
    input.removeAttribute('aria-describedby');
  }
}

form.noValidate = true;
form.addEventListener('input', ({target}) => {
  if (target.hasAttribute('aria-invalid')) updateFieldError(target);
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (submitButton.disabled) return;

  if (!form.checkValidity()) {
    for (const input of form.querySelectorAll('.field input')) updateFieldError(input);
    form.querySelector(':invalid').focus();
    return;
  }
  const data = new FormData(form);
  if (!form.elements.motivation.files.length) data.delete('motivation');

  const attachmentControls = form.querySelectorAll('input[type="file"], .remove-attachment');
  attachmentControls.forEach(control => { control.disabled = true; });
  submitButton.disabled = true;
  submitButton.setAttribute('aria-busy', 'true');
  statusNote.hidden = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 60000);
  try {
    const response = await fetch(form.action, {
      method: 'POST',
      headers: { Accept: 'application/json' },
      body: data,
      credentials: 'omit',
      redirect: 'error',
      signal: controller.signal
    });
    const result = await response.json();
    const accepted = result.ok === true && typeof result.id === 'string' && result.id.length > 0;
    if (!response.ok || !accepted) {
      statusNote.textContent = response.status === 503
        ? 'De verzenddienst is tijdelijk niet beschikbaar. Probeer het later opnieuw.'
        : 'Je sollicitatie is niet bevestigd. Controleer je gegevens en probeer het opnieuw.';
      return;
    }
    form.reset();
    form.hidden = true;
    confirmation.hidden = false;
    confirmation.querySelector('h3').focus();
  } catch {
    statusNote.textContent = 'De verzending is niet bevestigd. Je gegevens en bestanden staan nog klaar.';
  } finally {
    clearTimeout(timeout);
    statusNote.hidden = form.hidden;
    submitButton.removeAttribute('aria-busy');
    attachmentControls.forEach(control => { control.disabled = false; });
    submitButton.disabled = false;
  }
});
submitButton.disabled = false;
