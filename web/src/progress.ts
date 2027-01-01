// Use the same key on the guide and the tracker. Reordering steps preserves checks.
export function bindProgress(root: HTMLElement, note: HTMLElement, update: () => void) {
  const inputs = [...root.querySelectorAll<HTMLInputElement>('input[data-task]')];
  const key = (input: HTMLInputElement) => 'rp:gta6:' + input.dataset.task;
  const warn = () => note.textContent = 'Storage unavailable. Changes may be lost when you leave.';
  const refresh = () => {
    try {
      for (const input of inputs) input.checked = localStorage.getItem(key(input)) === '1';
    } catch { warn(); }
    update();
  };
  const save = (input: HTMLInputElement) => {
    try {
      if (input.checked) localStorage.setItem(key(input), '1');
      else localStorage.removeItem(key(input));
    } catch { warn(); }
  };
  for (const input of inputs) input.onchange = () => { save(input); update(); };
  window.addEventListener('storage', refresh);
  window.addEventListener('pageshow', refresh);
  note.textContent = 'Progress saved in this browser only.';
  refresh();
  return {
    reset() {
      for (const input of inputs) { input.checked = false; save(input); }
      update();
    },
    disconnect() {
      window.removeEventListener('storage', refresh);
      window.removeEventListener('pageshow', refresh);
    }
  };
}
