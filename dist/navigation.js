const masthead = document.querySelector('.masthead');
const exploreButton = document.querySelector('.explore-toggle');
const menuReveal = masthead.querySelector('.menu-reveal');
const mobileExplore = document.querySelector('.mobile-explore');
const navBrand = masthead.querySelector('.brand');
const mobileViewport = window.matchMedia('(max-width: 900px)');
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
  target.scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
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
  if (focusedLink) document.querySelector('.desktop-nav a[href="' + focusedLink.getAttribute('href') + '"]').focus({ preventScroll: true });
  else if (buttonFocused) navBrand.focus({ preventScroll: true });
});
document.querySelector('[data-year]').textContent = new Date().getFullYear();
