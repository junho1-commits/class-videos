// 장면 목록을 누르면 그 장면부터 재생하고, 주소의 #t=초 로 시작 위치를 정한다.
(function () {
  var video = document.getElementById('video');
  if (!video) return;
  var chapters = Array.prototype.slice.call(document.querySelectorAll('.chapter'));

  function seek(t, play) {
    var go = function () {
      video.currentTime = t;
      if (play) { var p = video.play(); if (p && p.catch) p.catch(function () {}); }
    };
    if (video.readyState >= 1) go(); else video.addEventListener('loadedmetadata', go, { once: true });
  }

  chapters.forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      seek(parseFloat(a.dataset.t), true);
      history.replaceState(null, '', '#t=' + a.dataset.t);
      video.focus({ preventScroll: true });
      video.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    });
  });

  // 지금 나오는 장면 표시
  video.addEventListener('timeupdate', function () {
    var now = video.currentTime, cur = null;
    chapters.forEach(function (a) { if (parseFloat(a.dataset.t) <= now + 0.25) cur = a; });
    chapters.forEach(function (a) {
      if (a === cur) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
    });
  });

  var m = location.hash.match(/^#t=([\d.]+)/);
  if (m) seek(parseFloat(m[1]), false);
})();
