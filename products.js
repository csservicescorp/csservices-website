// Share an exact finish without collecting customer details or sending anything automatically.
(() => {
  const byId = id => document.getElementById(id);
  const doors = Array.from(document.querySelectorAll('.door'));
  const viewer = byId('doorViewer');
  const links = document.querySelectorAll('.collection-link');
  const vinyl = byId('vinyl');
  let currentDoor = 0;

  function showDoor(index) {
    currentDoor = (index + doors.length) % doors.length;
    const door = doors[currentDoor];
    const name = door.querySelector('strong').textContent;
    byId('doorPhoto').src = door.href;
    byId('doorPhoto').alt = name + ' cabinet door and drawer front';
    byId('doorName').textContent = name;
    byId('doorCode').textContent = door.dataset.code;
    prepareShare('cabinet', 'ProCraft cabinet', name, door.dataset.code);
  }

  doors.forEach((door, index) => door.addEventListener('click', event => {
    if (!viewer.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    showDoor(index);
    viewer.showModal();
  }));
  viewer.querySelector('.viewer-close').onclick = () => viewer.close();
  viewer.querySelector('.viewer-prev').onclick = () => showDoor(currentDoor - 1);
  viewer.querySelector('.viewer-next').onclick = () => showDoor(currentDoor + 1);
  viewer.addEventListener('click', event => {
    if (event.target === viewer) viewer.close();
  });
  viewer.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') showDoor(currentDoor - 1);
    if (event.key === 'ArrowRight') showDoor(currentDoor + 1);
  });
  const photo = viewer.querySelector('.viewer-photo');
  let start;
  photo.addEventListener('touchstart', event => {
    start = event.touches.length === 1 ? event.touches[0] : null;
  }, { passive: true });
  photo.addEventListener('touchend', event => {
    if (!start || event.touches.length) return;
    const dx = event.changedTouches[0].clientX - start.clientX;
    const dy = event.changedTouches[0].clientY - start.clientY;
    start = null;
    if (Math.abs(dx) > Math.max(45, Math.abs(dy))) showDoor(currentDoor + (dx < 0 ? 1 : -1));
  }, { passive: true });

  function currentSection() {
    return vinyl.getBoundingClientRect().top <= links[0].getBoundingClientRect().bottom + 12 ? 'vinyl' : 'cabinets';
  }
  let active;
  function markActive() {
    const current = currentSection();
    if (active === current) return;
    active = current;
    links.forEach(link => {
      if (link.hash === '#' + current) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  document.addEventListener('scroll', markActive, { passive: true });
  window.addEventListener('resize', markActive);
  markActive();

  function prepareShare(kind, label, name, code) {
    const actions = byId(kind + 'Actions');
    const url = 'https://csservicesfl.com/products#' + kind + '-' + code;
    const details = label + ' - ' + name + ' (' + code + ')\n' + url;
    const message = 'Hi CS Services! I like this ' + label + ': ' + name + ' (' + code + ').\n' + url;
    actions.querySelector('a').href = 'https://wa.me/19542631159?text=' + encodeURIComponent(message);
    const button = actions.querySelector('button');
    const status = button.querySelector('span');
    const field = actions.querySelector('textarea');
    field.hidden = true;
    field.value = details;
    status.textContent = 'Copy details';
    button.onclick = async () => {
      try {
        await navigator.clipboard.writeText(details);
        if (field.value !== details) return;
        status.textContent = 'Copied!';
        setTimeout(() => { if (field.value === details) status.textContent = 'Copy details'; }, 2200);
      } catch {
        if (field.value !== details) return;
        field.hidden = false;
        field.focus();
        field.select();
        status.textContent = 'Copy the text below';
      }
    };
  }

  function updateFloorShare() {
    prepareShare('floor', 'vinyl flooring', byId('flName').textContent, byId('flCode').textContent);
  }
  new MutationObserver(updateFloorShare).observe(byId('flCode'), { childList: true });
  updateFloorShare();

  // A shared link opens the named door or room color, even in a new session.
  function openSharedFinish() {
    const hash = location.hash;
    const index = doors.findIndex(door => hash === '#cabinet-' + door.dataset.code);
    if (index >= 0) {
      doors[index].scrollIntoView({ block: 'center' });
      showDoor(index);
      if (!viewer.open && viewer.showModal) viewer.showModal();
      return;
    }
    if (viewer.open) viewer.close();
    const swatch = Array.from(document.querySelectorAll('.fl-sw')).find(el => hash === '#floor-' + el.dataset.code);
    if (swatch) {
      swatch.click();
      vinyl.scrollIntoView();
    }
  }
  window.addEventListener('hashchange', openSharedFinish);
  openSharedFinish();
})();
