// Runs in <head> before the page is drawn: picks the theme (saved choice or the default) and loads its fonts.
var THEMES = {signal: 'Сигнал', mork: 'Мьорк', grimoire: 'Гримоар', plague: 'Чума'}, DEFAULT_THEME = 'signal';
var THEME_FONTS = {
  signal: 'family=Russo+One&family=JetBrains+Mono:ital,wght@0,400;0,700;1,400',
  mork: 'family=Rubik+Distressed&family=Oswald:wght@500;700&family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Serif:ital,wght@0,400;0,600;1,400',
  grimoire: 'family=Ruslan+Display&family=Alegreya+SC:wght@500;700&family=Alegreya:ital,wght@0,400;0,600;1,400',
  plague: 'family=Rubik+Distressed&family=Oswald:wght@500;700&family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Serif:ital,wght@0,400;0,600;1,400'
};
var THEME = null;
try { THEME = localStorage.getItem('theme'); } catch (e) {}
function setTheme(t) {
  if (!THEMES[t]) t = DEFAULT_THEME;
  THEME = t;
  document.documentElement.setAttribute('data-theme', t);
  var link = document.getElementById('theme-fonts');
  if (!link) {
    link = document.createElement('link');
    link.id = 'theme-fonts';
    link.rel = 'stylesheet';
    document.head.appendChild(link);
  }
  link.href = 'https://fonts.googleapis.com/css2?' + THEME_FONTS[t] + '&display=swap';
}
setTheme(THEME);
