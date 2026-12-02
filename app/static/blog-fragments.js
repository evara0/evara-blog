(() => {
  function followArticleFragment() {
    const link = document.getElementById(location.hash.slice(1));
    if (link?.matches("a[data-blog-fragment]")) {
      location.replace(link.href);
    }
  }

  followArticleFragment();
  window.addEventListener("hashchange", followArticleFragment);
})();
