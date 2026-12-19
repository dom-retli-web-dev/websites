(function () {
  var button = document.querySelector('.nav__toggle');
  var menu = document.getElementById('menu');
  if (!button || !menu) return;
  button.addEventListener('click', function () {
    var open = menu.classList.toggle('open');
    button.setAttribute('aria-expanded', String(open));
  });
})();

// Text buttons: a phone opens its texting app. On a computer, show Joe's number and what to send instead.
(function () {
  var card = document.getElementById('textcard');
  if (!card || !card.showModal) return;
  var mouse = window.matchMedia('(hover: hover) and (pointer: fine)');
  var phone = /Android|iPhone|iPad/.test(navigator.userAgent);
  var mac = card.querySelector('.textcard__mac');
  document.addEventListener('click', function (event) {
    var link = event.target.closest('a[href^="sms:"]');
    if (!link || card.contains(link) || phone || !mouse.matches) return;
    event.preventDefault();
    mac.hidden = !/Mac/.test(navigator.platform);
    mac.querySelector('a').href = link.href;
    card.showModal();
  });
  card.addEventListener('click', function (event) {
    if (event.target === card) card.close();
  });
})();
