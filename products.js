// Products keeps one cabinet and one floor per quote. Browsing alone never adds a finish.
(() => {
  const byId = id => document.getElementById(id);
  const doors = Array.from(document.querySelectorAll('.door'));
  const viewer = byId('doorViewer');
  const form = byId('leadForm');
  const project = byId('lf-service');
  const picks = { cabinet: null, vinyl: null };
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
    byId('chooseDoor').textContent = picks.cabinet?.code === door.dataset.code
      ? 'View my quote' : picks.cabinet ? 'Replace cabinet' : 'Select this cabinet';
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

  function updateQuote() {
    const items = Object.entries(picks).filter(([, item]) => item);
    byId('itemCount').hidden = !items.length;
    byId('itemCount').textContent = String(items.length);
    byId('selections').hidden = !items.length;
    byId('chosenItems').replaceChildren();
    doors.forEach(door => {
      const selected = door.dataset.code === picks.cabinet?.code;
      door.classList.toggle('selected', selected);
      door.setAttribute('aria-label', 'View ' + door.querySelector('strong').textContent + ', ' + door.dataset.code + (selected ? ', selected' : ''));
    });
    for (const [type, item] of items) {
      const row = document.createElement('div');
      row.className = 'chosen-item';
      const image = new Image();
      image.src = item.src;
      image.alt = '';
      const label = document.createElement('div');
      const line = document.createElement('span');
      line.textContent = item.category;
      label.append(line, item.name + ' (' + item.code + ')');
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = '×';
      remove.setAttribute('aria-label', 'Remove ' + item.name);
      remove.onclick = () => {
        picks[type] = null;
        updateQuote();
        (byId('chosenItems').querySelector('button') || byId('lf-name')).focus({ preventScroll: true });
      };
      row.append(image, label, remove);
      byId('chosenItems').append(row);
    }
    project.selectedIndex = picks.cabinet ? (picks.vinyl ? 2 : 0) : (picks.vinyl || currentSection() === 'vinyl' ? 1 : 0);
    updateDetails();
    updateFloorAction();
  }

  function updateDetails() {
    const lines = Object.values(picks).filter(Boolean)
      .map(item => item.category + ' - ' + item.name + ' (' + item.code + ')');
    if (project.selectedIndex === 2) lines.unshift('Project - Cabinets and vinyl flooring');
    else if (project.selectedIndex === 0 && !picks.cabinet) lines.unshift('Project - Cabinets');
    byId('selectedProducts').value = lines.join('\n');
  }

  project.addEventListener('change', () => {
    const index = project.selectedIndex;
    if (index === 0) picks.vinyl = null;
    else if (index === 1) picks.cabinet = null;
    else if (index === 3) picks.cabinet = picks.vinyl = null;
    updateQuote();
    project.selectedIndex = index;
    updateDetails();
  });

  function selectDoor() {
    picks.cabinet = { category: 'ProCraft cabinet', name: byId('doorName').textContent,
      code: byId('doorCode').textContent, src: byId('doorPhoto').src };
    updateQuote();
    viewer.close();
  }
  byId('chooseDoor').onclick = () => {
    selectDoor();
    location.hash = 'lead-form';
    byId('lead-form').scrollIntoView();
  };
  byId('viewerFloor').onclick = selectDoor;
  byId('chooseFloor').onclick = () => {
    const chip = document.querySelector('.fl-sw[aria-pressed="true"]');
    picks.vinyl = { category: 'Coastal Collection vinyl', name: byId('flName').textContent,
      code: byId('flCode').textContent, src: chip.dataset.swatch };
    updateQuote();
  };
  function updateFloorAction() {
    byId('chooseFloor').textContent = picks.vinyl?.code === byId('flCode').textContent
      ? 'View my quote' : picks.vinyl ? 'Replace floor' : 'Select this floor';
  }
  new MutationObserver(updateFloorAction).observe(byId('flCode'), { childList: true });
  form.addEventListener('reset', () => {
    picks.cabinet = picks.vinyl = null;
    queueMicrotask(updateQuote);
  });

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
  document.querySelectorAll('a[href="#lead-form"]').forEach(link => {
    link.addEventListener('click', () => {
      if (!picks.cabinet && !picks.vinyl) {
        project.selectedIndex = currentSection() === 'vinyl' ? 1 : 0;
        updateDetails();
      }
    });
  });
  markActive();
  updateQuote();
})();
