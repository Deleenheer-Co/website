(() => {
  const list = document.querySelector('[data-news-list]');
  const archive = list?.dataset.newsList === 'archive';
  const detail = document.querySelector('[data-news-article]');
  const stage = document.querySelector('[data-news-stage]');
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const params = new URLSearchParams(location.search);
  const page = params.get('pagina') || '1';
  const slug = params.get('artikel');
  const validSlug = slug && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug);
  const status = document.querySelector('[data-news-status]');
  const message = status.querySelector('span');
  const retry = document.querySelector('[data-news-retry]');
  const template = document.getElementById('news-item');
  const pagination = document.querySelector('.archive-pagination');
  const dateFormat = new Intl.DateTimeFormat('nl-BE', { dateStyle: 'long', timeZone: 'UTC' });
  let activeRequest;

  function showDate(time, date) {
    time.dateTime = date;
    time.textContent = dateFormat.format(new Date(date + 'T00:00:00Z'));
  }

  function renderCard(article) {
    const item = template.content.firstElementChild.cloneNode(true);
    const link = item.querySelector('a');
    const articlePage = new URL('artikel.html', location.href);
    articlePage.searchParams.set('artikel', new URL(article.url).pathname.split('/').pop());
    if (archive && page !== '1') articlePage.searchParams.set('pagina', page);
    link.href = articlePage.href;
    link.textContent = article.title;
    showDate(item.querySelector('time'), article.date);
    const topic = item.querySelector('p');
    if (article.topic) topic.textContent = article.topic;
    else topic.remove();
    const photo = item.querySelector('img');
    if (article.image) {
      photo.addEventListener('error', () => photo.remove(), { once: true });
      photo.src = article.image;
    } else photo.remove();
    return item;
  }

  function showArticle(article) {
    detail.querySelector('h1').textContent = article.title;
    document.title = article.title + ' | De Leenheer & C°';
    showDate(detail.querySelector('time'), article.date);
    const photo = detail.querySelector('img');
    photo.hidden = !article.image;
    if (article.image) photo.src = article.image;
    const intro = detail.querySelector('.article-intro');
    intro.textContent = article.intro;
    intro.hidden = !article.intro;
    // The endpoint rebuilds the editorial body using an allowlist of elements and links.
    detail.querySelector('.article-body').innerHTML = article.body;
    detail.hidden = false;
    status.hidden = true;
  }

  function showPagination(page, pages) {
    for (const [rel, target] of [['prev', page - 1], ['next', page + 1]]) {
      const link = pagination.querySelector('[rel="' + rel + '"]');
      link.hidden = target < 1 || target > pages;
      if (link.hidden) link.removeAttribute('href');
      else link.href = target === 1 ? 'sectornieuws.html' : '?pagina=' + target;
    }
    pagination.querySelector('[data-news-page]').textContent = 'Pagina ' + page + ' van ' + pages;
    pagination.hidden = pages < 2;
  }

  function settleStage(previousHeight, reveal) {
    stage.getAnimations().forEach(animation => animation.cancel());
    stage.classList.remove('is-pending');
    stage.style.removeProperty('min-height');
    status.classList.remove('is-loading');
    if (reducedMotion.matches) return;

    const height = stage.offsetHeight;
    const timing = { duration: 320, easing: 'cubic-bezier(.2,.7,.2,1)' };
    if (height !== previousHeight) {
      stage.animate([
        { height: previousHeight + 'px', overflow: 'clip' },
        { height: height + 'px', overflow: 'clip' }
      ], timing);
    }
    if (reveal) (list || detail).animate([{ opacity: 0 }, { opacity: 1 }], timing);
  }

  async function loadNews() {
    activeRequest?.abort();
    const request = new AbortController();
    activeRequest = request;
    const hadContent = detail ? !detail.hidden : list.childElementCount > 0;
    let previousHeight;
    let reveal = false;
    if (!status.hidden && !stage.classList.contains('is-pending')) {
      stage.style.minHeight = stage.offsetHeight + 'px';
    }
    retry.hidden = true;
    status.classList.add('is-loading');
    status.hidden = false;
    message.textContent = detail ? 'Artikel laden…' : 'Nieuwsberichten laden…';
    try {
      const endpoint = new URL(document.querySelector('meta[name="office-news-url"]').content, location.href);
      if (detail) {
        if (!validSlug) {
          message.textContent = 'Open een artikel vanuit het nieuwsoverzicht.';
          return;
        }
        endpoint.searchParams.set('artikel', slug);
      } else {
        endpoint.searchParams.set('pagina', archive ? page : '1');
        if (!archive) endpoint.searchParams.set('limiet', '2');
      }
      const response = await fetch(endpoint, { cache: 'no-store', credentials: 'omit', signal: request.signal });
      if (request.signal.aborted) return;
      if (detail && response.status === 404) {
        previousHeight = stage.offsetHeight;
        detail.hidden = true;
        message.textContent = 'Dit artikel is niet meer beschikbaar.';
        return;
      }
      if (!response.ok) throw new Error('HTTP ' + response.status);
      const news = await response.json();
      if (request.signal.aborted) return;
      previousHeight = stage.offsetHeight;
      if (detail) {
        showArticle(news);
        reveal = !hadContent;
        return;
      }
      list.replaceChildren(...news.articles.map(renderCard));
      if (archive) showPagination(news.page, news.pages);
      status.hidden = news.articles.length > 0;
      reveal = status.hidden && !hadContent;
      if (!status.hidden) message.textContent = 'Er zijn momenteel geen nieuwsberichten.';
    } catch {
      if (request.signal.aborted) return;
      message.textContent = detail ? 'We konden het artikel niet laden.' : 'We konden de nieuwsberichten niet laden.';
      retry.hidden = false;
    } finally {
      if (activeRequest === request) settleStage(previousHeight ?? stage.offsetHeight, reveal);
    }
  }

  if (detail) {
    const back = document.querySelector('[data-article-back]');
    if (/^[1-9][0-9]*$/.test(page) && page !== '1') back.href = 'sectornieuws.html?pagina=' + page;
    const photo = detail.querySelector('img');
    photo.addEventListener('error', () => { photo.hidden = true; });
  }
  retry.addEventListener('click', loadNews);
  window.addEventListener('pageshow', event => { if (event.persisted) loadNews(); });
  loadNews();
})();
