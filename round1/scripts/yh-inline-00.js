try {
    var forced = '';
    var match = document.cookie.match(/(?:^|;)\s*pcs=([^;]*)/);
    var raw = ''; try { raw = match ? decodeURIComponent(match[1]) : ''; } catch(e) { raw = match ? match[1] : ''; }
    var cookieTheme = (raw === 'dark' || raw === 'light' || raw === 'auto') ? raw : '';
    var pref = forced || cookieTheme || 'auto';
    var DARK = 'uds-color-mode-dark';
    var LIGHT = 'uds-color-mode-light';
    var applyTheme = function(isDark) { document.documentElement.classList.toggle(DARK, isDark); document.documentElement.classList.toggle(LIGHT, !isDark); document.documentElement.style.colorScheme = isDark ? 'dark' : 'light'; };
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    var mqChangeHandler = null;
    var isDark = pref === 'auto' ? mq.matches : pref === 'dark';
    var applyPref = function(val) {
      if (mqChangeHandler) { mq.removeEventListener('change', mqChangeHandler); mqChangeHandler = null; }
      if (val === 'auto') {
        isDark = mq.matches;
        applyTheme(isDark);
        mqChangeHandler = function(e) { isDark = e.matches; applyTheme(isDark); };
        mq.addEventListener('change', mqChangeHandler);
      } else {
        isDark = val === 'dark';
        applyTheme(isDark);
      }
    };
    applyPref(pref);
    if (!forced) {
      window.addEventListener('uh:appearance-change', function(e) {
        var val = e && e.detail && e.detail.value;
        if (val === 'dark' || val === 'light' || val === 'auto') { applyPref(val); }
      });
    }
    var reapply = function() { applyTheme(isDark); };
    var observer = new MutationObserver(function() {
      if (isDark ? !document.documentElement.classList.contains(DARK) : !document.documentElement.classList.contains(LIGHT)) { reapply(); }
    });
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
    var disconnectObserver = function() {
      observer.disconnect();
      if (isDark ? !document.documentElement.classList.contains(DARK) : !document.documentElement.classList.contains(LIGHT)) { reapply(); }
    };
    var disconnectTimer = setTimeout(disconnectObserver, 5000);
    addEventListener('nca:hydrated', function() { clearTimeout(disconnectTimer); requestAnimationFrame(disconnectObserver); }, { once: true });
  } catch(e) {}