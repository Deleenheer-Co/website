const navLinks = document.querySelectorAll('.desktop-nav a, .mobile-explore a');
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
// The alternate order is available on the review link shared with the office.
if (new URLSearchParams(location.search).get('volgorde') === 'verhaal-eerst') {
  document.querySelector('#expertise').before(document.querySelector('#kantoor'));
  document.querySelectorAll('.desktop-nav, .mobile-explore').forEach(nav => {
    nav.prepend(nav.querySelector('a[href="#kantoor"]'));
  });
}
const sections = [...document.querySelectorAll('main > section[data-number]')];
let ticking = false;
function updateScroll() {
  const current = sections.filter(section => section.getBoundingClientRect().top <= innerHeight * .45).pop() || sections[0];
  navLinks.forEach(link => {
    if (link.hash === '#' + current.id) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  });
  ticking = false;
}
function requestScrollUpdate() { if (!ticking) { requestAnimationFrame(updateScroll); ticking = true; } }
window.addEventListener('scroll', requestScrollUpdate, { passive: true });
window.addEventListener('resize', requestScrollUpdate);
reduceMotion.addEventListener('change', requestScrollUpdate);
updateScroll();
if ('IntersectionObserver' in window && !reduceMotion.matches) {
  const revealObserver = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        revealObserver.unobserve(entry.target);
      }
    });
  }, { threshold: .08, rootMargin: '0px 0px -25px 0px' });
  document.querySelectorAll('[data-reveal]').forEach(element => revealObserver.observe(element));
  document.body.classList.add('motion-ready');
}

if (location.hash === '#privacy') location.replace('privacy.html');

const contactForm = document.getElementById('contact-form');
const attachment = contactForm.querySelector('.contact-attachment');
const contactFile = attachment.querySelector('input');
const fileRow = attachment.querySelector('template');
const attachments = new Set();
const contactSubmit = contactForm.querySelector('[type="submit"]');
const contactStatus = document.getElementById('contact-status');
attachment.hidden = false;

function updateContactFiles() {
  const invalid = Array.from(attachments).find(file =>
    !/\.pdf$/i.test(file.name) || !file.size || file.size > 4 * 1024 * 1024
  );
  contactFile.setCustomValidity(invalid ? invalid.name + ': kies een pdf van maximaal 4 MB.' : '');
  contactStatus.textContent = '';
}

contactFile.addEventListener('change', () => {
  for (const file of contactFile.files) {
    attachments.add(file);
    const row = fileRow.content.firstElementChild.cloneNode(true);
    row.querySelector('.upload-filename').textContent = file.name;
    const remove = row.querySelector('button');
    remove.setAttribute('aria-label', file.name + ' verwijderen');
    remove.addEventListener('click', () => {
      attachments.delete(file);
      row.remove();
      updateContactFiles();
      contactFile.focus();
    });
    fileRow.before(row);
  }
  contactFile.value = '';
  updateContactFiles();
  contactFile.reportValidity();
});
contactForm.addEventListener('reset', () => {
  attachments.clear();
  attachment.querySelectorAll('.upload-selection').forEach(row => row.remove());
  updateContactFiles();
});

contactForm.addEventListener('submit', async event => {
  event.preventDefault();
  if (contactSubmit.disabled) return;
  const endpoint = contactForm.getAttribute('action');
  if (!endpoint) {
    contactStatus.textContent = 'Online verzenden is binnenkort mogelijk. U kunt ons bereiken via kantoor@deleenheer.be.';
    return;
  }

  const data = new FormData(contactForm);
  let index = 0;
  for (const file of attachments) data.append('bijlage_' + (++index), file);
  const controls = Array.from(contactForm.elements).filter(control => !control.disabled);
  controls.forEach(control => { control.disabled = true; });
  contactSubmit.textContent = 'Bericht versturen…';
  contactSubmit.setAttribute('aria-busy', 'true');
  contactStatus.textContent = '';
  try {
    const response = await fetch(endpoint, {
      method: 'POST', body: data, headers: { Accept: 'application/json' },
      credentials: 'omit', redirect: 'error', signal: AbortSignal.timeout(60000)
    });
    const receipt = await response.json();
    if (!response.ok || receipt.ok !== true || !receipt.id) throw new Error('Geen ontvangstbevestiging');
    contactForm.reset();
    contactStatus.textContent = 'Bedankt. Uw bericht is goed ontvangen.';
  } catch {
    contactStatus.textContent = 'De verzending is niet bevestigd. Uw bericht en bijlagen staan nog klaar.';
  } finally {
    controls.forEach(control => { control.disabled = false; });
    contactSubmit.textContent = 'Verstuur bericht';
    contactSubmit.removeAttribute('aria-busy');
  }
});
contactSubmit.disabled = false;

function setupTopicPicker(select) {
  const field = select.parentElement;
  const trigger = document.createElement('button');
  trigger.type = 'button';
  trigger.id = 'topic-picker';
  trigger.className = 'topic-trigger';
  trigger.setAttribute('aria-haspopup', 'listbox');
  trigger.setAttribute('aria-expanded', 'false');
  trigger.setAttribute('aria-labelledby', 'topic-label topic-picker');

  const list = document.createElement('div');
  list.className = 'topic-options';
  list.id = 'topic-options';
  list.hidden = true;
  list.setAttribute('role', 'listbox');
  list.setAttribute('aria-labelledby', 'topic-label');
  trigger.setAttribute('aria-controls', list.id);

  const items = Array.from(select.options, (option, index) => {
    const item = document.createElement('div');
    item.setAttribute('role', 'option');
    item.tabIndex = -1;
    item.textContent = option.text;
    item.addEventListener('click', () => choose(index));
    list.append(item);
    return item;
  });
  function sync() {
    trigger.textContent = select.selectedOptions[0].text;
    items.forEach((item, index) => item.setAttribute('aria-selected', String(index === select.selectedIndex)));
  }
  function close(restoreFocus = false) {
    list.hidden = true;
    trigger.setAttribute('aria-expanded', 'false');
    if (restoreFocus) trigger.focus();
  }
  function open() {
    list.hidden = false;
    trigger.setAttribute('aria-expanded', 'true');
    const spaceBelow = document.documentElement.clientHeight - trigger.getBoundingClientRect().bottom;
    field.classList.toggle('opens-up', spaceBelow < list.offsetHeight && trigger.getBoundingClientRect().top > spaceBelow);
    items[select.selectedIndex].focus({preventScroll:true});
  }
  function choose(index) {
    select.selectedIndex = index;
    select.dispatchEvent(new Event('change', {bubbles:true}));
    close(true);
  }
  trigger.addEventListener('click', () => list.hidden ? open() : close());
  trigger.addEventListener('keydown', event => {
    if (['ArrowDown','ArrowUp'].includes(event.key)) {
      event.preventDefault();
      open();
    }
  });
  list.addEventListener('keydown', event => {
    const index = items.indexOf(document.activeElement);
    let next;
    switch (event.key) {
      case 'ArrowDown': next = Math.min(index + 1, items.length - 1); break;
      case 'ArrowUp': next = Math.max(index - 1, 0); break;
      case 'Home': next = 0; break;
      case 'End': next = items.length - 1; break;
      case 'Enter': case ' ': event.preventDefault(); choose(index); return;
      case 'Escape': event.preventDefault(); close(true); return;
      case 'Tab': close(true); return;
      default:
        if (event.key.length !== 1 || event.ctrlKey || event.metaKey || event.altKey) return;
        next = items.findIndex(item => item.textContent.toLowerCase().startsWith(event.key.toLowerCase()));
        if (next < 0) return;
    }
    event.preventDefault();
    items[next].focus();
  });
  document.addEventListener('pointerdown', event => {
    if (!list.hidden && !field.contains(event.target)) close();
  });
  field.addEventListener('focusout', event => {
    if (event.relatedTarget && !field.contains(event.relatedTarget)) close();
  });
  select.addEventListener('change', sync);
  select.form.addEventListener('reset', () => requestAnimationFrame(sync));
  select.hidden = true;
  field.querySelector('label').htmlFor = trigger.id;
  field.append(trigger, list);
  sync();
}
setupTopicPicker(contactForm.elements.topic);
