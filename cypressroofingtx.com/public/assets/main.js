(function () {
  var button = document.querySelector('.nav__toggle');
  var menu = document.getElementById('menu');
  if (!button || !menu) return;
  button.addEventListener('click', function () {
    var open = menu.classList.toggle('open');
    button.setAttribute('aria-expanded', String(open));
  });
})();
