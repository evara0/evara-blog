(() => {
  const toc = document.querySelector('.reader-toc');
  const toggle = document.querySelector('.reader-toggle');
  const overlay = document.querySelector('.reader-overlay');
  const frame = document.querySelector('.article-document iframe');
  const top = document.querySelector('.reader-top');
  function close(restore = false) {
    if (!toc) return;
    toc.classList.remove('is-open'); overlay.hidden = true;
    toggle.setAttribute('aria-expanded', 'false');
    if (restore) toggle.focus();
  }
  if (toc) {
    toggle.addEventListener('click', () => { toc.classList.add('is-open'); overlay.hidden = false; toggle.setAttribute('aria-expanded','true'); toc.querySelector('.reader-close').focus(); });
    toc.querySelector('.reader-close').addEventListener('click', () => close(true));
    overlay.addEventListener('click', () => close(true));
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && toc.classList.contains('is-open')) close(true); });
    toc.addEventListener('click', e => {
      const link = e.target.closest('a'); if (!link) return;
      close();
      if (frame) {
        e.preventDefault();
        frame.src = link.href;
        frame.scrollIntoView({block:'start'});
        toc.querySelectorAll('a').forEach(item => item.removeAttribute('aria-current'));
        link.setAttribute('aria-current', 'location');
      }
    });
    if (!frame) {
      const links = [...toc.querySelectorAll('a')];
      const update = () => { let active = null; for (const link of links) { const el = document.getElementById(decodeURIComponent(link.hash.slice(1))); if (el && el.getBoundingClientRect().top < innerHeight * .27) active = link; } links.forEach(link => { if (link === active) link.setAttribute('aria-current','location'); else link.removeAttribute('aria-current'); }); };
      addEventListener('scroll', update, {passive:true}); update();
    }
  }
  top.addEventListener('click', e => { e.preventDefault(); if (frame) frame.src = frame.src.split('#')[0]; window.scrollTo({top:0, behavior:'auto'}); });
})();
