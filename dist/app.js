const navLinks = document.querySelectorAll('.desktop-nav a, .mobile-explore a');
const masthead = document.querySelector('.masthead');
const exploreButton = document.querySelector('.explore-toggle');
const menuReveal = masthead.querySelector('.menu-reveal');
const mobileExplore = document.querySelector('.mobile-explore');
const navBrand = masthead.querySelector('.brand');
const mobileViewport = window.matchMedia('(max-width: 900px)');
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
let exploreOpen = false;
let exploreRevision = 0;
async function setExplore(open) {
  const revision = ++exploreRevision;
  exploreOpen = open;
  exploreButton.setAttribute('aria-expanded', String(open));
  exploreButton.setAttribute('aria-label', open ? 'Sluiten' : 'Menu');
  mobileExplore.inert = !open;
  masthead.classList.toggle('is-exploring', open);
  await Promise.allSettled(menuReveal.getAnimations().map(animation => animation.finished));
  return revision === exploreRevision;
}
exploreButton.addEventListener('click', () => setExplore(!exploreOpen));
navBrand.addEventListener('click', () => { if (exploreOpen) setExplore(false); });
masthead.addEventListener('focusout', event => {
  if (exploreOpen && event.relatedTarget && !masthead.contains(event.relatedTarget)) setExplore(false);
});
mobileExplore.addEventListener('click', async event => {
  const link = event.target.closest('a[href^="#"]');
  if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  const target = document.querySelector(link.hash);
  if (!(await setExplore(false)) || !target) return;
  if (location.hash !== link.hash) history.pushState(null, '', link.hash);
  target.tabIndex = -1;
  target.focus({ preventScroll: true });
  target.scrollIntoView({ block: 'start', behavior: reduceMotion.matches ? 'instant' : 'smooth' });
});
masthead.addEventListener('keydown', event => {
  if (event.key !== 'Escape' || !exploreOpen) return;
  event.preventDefault();
  setExplore(false);
  exploreButton.focus({ preventScroll: true });
});
mobileViewport.addEventListener('change', event => {
  if (event.matches) {
    if (document.activeElement.closest('.desktop-nav a')) exploreButton.focus({ preventScroll: true });
    return;
  }
  const focusedLink = document.activeElement.closest('.mobile-explore a');
  const buttonFocused = document.activeElement === exploreButton;
  setExplore(false);
  if (focusedLink) document.querySelector('.desktop-nav a[href="' + focusedLink.hash + '"]').focus({ preventScroll: true });
  else if (buttonFocused) navBrand.focus({ preventScroll: true });
});
document.querySelector('[data-year]').textContent = new Date().getFullYear();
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

const newsButton = document.querySelector('#news-toggle');
const newsPanel = document.querySelector('#news-panel');
newsButton.addEventListener('click', () => {
  const open = newsButton.getAttribute('aria-expanded') !== 'true';
  newsButton.setAttribute('aria-expanded', String(open));
  newsButton.firstElementChild.textContent = open ? 'Sluit het sectornieuws' : 'Bekijk het sectornieuws';
  newsPanel.hidden = !open;
  const frameHost = document.querySelector('#news-frame');
  if (open && !frameHost.firstElementChild) {
    const frame = document.createElement('iframe');
    frame.title = 'Sectornieuws van De Leenheer & C° via Webwin';
    frame.src = 'https://deleenheer.webwin.be/';
    frame.referrerPolicy = 'no-referrer';
    frame.loading = 'lazy';
    frameHost.append(frame);
  }
});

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
