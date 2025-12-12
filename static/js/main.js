// Bootstrap toasts auto-dismiss
document.addEventListener('DOMContentLoaded', () => {
  const toastElList = [].slice.call(document.querySelectorAll('.toast'));
  toastElList.map(toastEl => {
    const t = new bootstrap.Toast(toastEl, { delay: 4000 });
    t.show();
  });
});

