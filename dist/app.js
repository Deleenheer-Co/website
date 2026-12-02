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

const mapDetails = document.querySelector('#office-map');
mapDetails.addEventListener('toggle', () => {
  const host = document.querySelector('#office-map-frame');
  if (!mapDetails.open || host.firstElementChild) return;
  const frame = document.createElement('iframe');
  frame.title = 'De Leenheer & C°, Westwing Park in Roeselare';
  frame.src = 'https://maps.google.com/maps?q=De+Leenheer+Kwadestraat+149%2F31+8800+Roeselare&t=m&z=16&output=embed';
  frame.referrerPolicy = 'no-referrer-when-downgrade';
  host.append(frame);
});

const applicationPanel = document.querySelector('#solliciteren');
function openApplication() {
  if (location.hash === '#solliciteren') applicationPanel.open = true;
}
document.querySelectorAll('[data-job]').forEach(link => link.addEventListener('click', () => {
  applicationPanel.open = true;
  const role = applicationPanel.querySelector('[name="role"]');
  role.value = link.dataset.job;
  role.focus({ preventScroll: true });
}));
window.addEventListener('hashchange', openApplication);
openApplication();

function openPrivacy() {
  if (window.location.hash === '#privacy') document.querySelector('#privacy details').open = true;
}
window.addEventListener('hashchange', openPrivacy);
document.querySelectorAll('a[href="#privacy"]').forEach(link => link.addEventListener('click', () => { document.querySelector('#privacy details').open = true; }));
openPrivacy();
