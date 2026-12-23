document.getElementById('themeToggle')?.addEventListener('click', () => {
  document.body.classList.toggle('light');
});

document.getElementById('contactForm')?.addEventListener('submit', (e) => {
  e.preventDefault();
  const nome = document.getElementById('nome').value.trim();
  const fb = document.getElementById('formFeedback');
  fb.textContent = `Obrigado, ${nome}! Sua mensagem foi validada com sucesso.`;
  e.target.reset();
});
