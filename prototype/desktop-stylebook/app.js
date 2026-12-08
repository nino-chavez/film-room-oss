const toast = document.querySelector('#toast');
document.querySelectorAll('[data-toast]').forEach((control) => {
  control.addEventListener('click', () => { toast.textContent = control.dataset.toast; });
});
document.querySelectorAll('[data-decision]').forEach((control) => {
  control.addEventListener('click', () => {
    document.querySelectorAll('[data-decision]').forEach((item) => item.classList.remove('selected'));
    control.classList.add('selected');
    toast.textContent = `${control.dataset.decision} is selected in this stylebook only; a production decision saves before navigation advances.`;
  });
});
const sections = [...document.querySelectorAll('main section[id]')];
const links = [...document.querySelectorAll('.side-nav a')];
const observer = new IntersectionObserver((entries) => entries.forEach((entry) => {
  if (!entry.isIntersecting) return;
  links.forEach((link) => link.classList.toggle('active', link.getAttribute('href') === `#${entry.target.id}`));
}), { rootMargin: '-20% 0px -70% 0px' });
sections.forEach((section) => observer.observe(section));
