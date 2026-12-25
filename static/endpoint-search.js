(() => {
  const panel = document.querySelector('.endpoint-search');
  const input = document.getElementById('endpoint-query');
  const count = document.getElementById('endpoint-count');
  if (!panel || !input || !count) return;
  const groups = [...document.querySelectorAll('[data-group]')];
  const normalize = value => value.toLowerCase().normalize('NFKC').trim();
  panel.hidden = false;
  input.addEventListener('input', () => {
    const terms = normalize(input.value).split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const group of groups) {
      let matches = 0;
      for (const row of group.querySelectorAll('[data-endpoint]')) {
        const haystack = normalize(group.querySelector('h2').textContent + ' ' + row.textContent);
        row.hidden = !terms.every(term => haystack.includes(term));
        if (!row.hidden) matches++;
      }
      group.hidden = matches === 0;
      visible += matches;
    }
    count.textContent = visible === 1 ? '1 endpoint' : visible + ' endpoints';
  });
})();
