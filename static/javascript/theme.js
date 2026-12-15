// Light/dark theme switch. Light is the default (data-bs-theme="light" on <html> in
// templates/base.html); a choice made with the navbar button is remembered in localStorage.
// Loaded in <head> without defer so a saved choice applies before the page paints.
(function () {
  'use strict';

  const STORAGE_KEY = 'theme';
  const root = document.documentElement;

  const readStored = () => {
    try {
      return localStorage.getItem(STORAGE_KEY);
    } catch (error) {
      // Storage can be blocked (private windows, strict privacy settings): fall back to light.
      console.warn('Theme preference unavailable:', error);
      return null;
    }
  };

  const apply = (theme) => {
    root.dataset.bsTheme = theme === 'dark' ? 'dark' : 'light';
  };

  const set = (theme) => {
    apply(theme);
    try {
      localStorage.setItem(STORAGE_KEY, root.dataset.bsTheme);
    } catch (error) {
      // The theme still changes for this page; it just won't be remembered.
      console.warn('Could not save theme preference:', error);
    }
  };

  apply(readStored());

  window.SiteTheme = {
    current: () => root.dataset.bsTheme,
    set,
  };
})();
