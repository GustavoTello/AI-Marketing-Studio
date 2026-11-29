
const chat = document.querySelector('#chat');
const form = document.querySelector('#chatForm');
const input = document.querySelector('#messageInput');
const photoInput = document.querySelector('#photoInput');
const uploadPreview = document.querySelector('#uploadPreview');
const resetBtn = document.querySelector('#resetBtn');
const sendBtn = document.querySelector('#sendBtn');

const artwork = document.querySelector('#artwork');
const copyPanel = document.querySelector('#copyPanel');
const adCopy = document.querySelector('#adCopy');
const copyBtn = document.querySelector('#copyBtn');
const downloadBtn = document.querySelector('#downloadBtn');
const pending = document.querySelector('.pending');

let conversation = [];
let selectedFile = null;
let selectedObjectUrl = null;
let generating = false;

const MAX_FILE_SIZE = 8 * 1024 * 1024;

function addMessage(role, text) {
  const row = document.createElement('div');
  row.className = `message ${role}`;

  if (role === 'assistant') {
    const avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.textContent = '✦';
    row.append(avatar);
  }

  const bubble = document.createElement('div');
  bubble.className = 'bubble';

  const paragraph = document.createElement('p');
  paragraph.textContent = text;
  paragraph.style.margin = '0';

  bubble.append(paragraph);
  row.append(bubble);
  chat.append(row);
  chat.scrollTop = chat.scrollHeight;

  return row;
}

function setGenerating(value) {
  generating = value;
  sendBtn.disabled = value;
  resetBtn.disabled = value;
  input.disabled = value;
  photoInput.disabled = value;

  if (pending) {
    pending.textContent = value ? 'Generando...' : 'Listo';
  }
}

function clearSelectedFile() {
  selectedFile = null;
  photoInput.value = '';

  if (selectedObjectUrl) {
    URL.revokeObjectURL(selectedObjectUrl);
    selectedObjectUrl = null;
  }

  uploadPreview.replaceChildren();
  uploadPreview.hidden = true;
}

photoInput.addEventListener('change', () => {
  const file = photoInput.files?.[0] || null;

  if (selectedObjectUrl) {
    URL.revokeObjectURL(selectedObjectUrl);
    selectedObjectUrl = null;
  }

  selectedFile = null;
  uploadPreview.replaceChildren();
  uploadPreview.hidden = true;

  if (!file) return;

  const allowedTypes = [
    'image/jpeg',
    'image/png',
    'image/webp'
  ];

  if (!allowedTypes.includes(file.type)) {
    addMessage(
      'assistant',
      'Formato no permitido. Selecciona una imagen JPG, PNG o WEBP.'
    );
    photoInput.value = '';
    return;
  }

  if (file.size > MAX_FILE_SIZE) {
    addMessage(
      'assistant',
      'La fotografía supera el límite de 8 MB.'
    );
    photoInput.value = '';
    return;
  }

  selectedFile = file;
  selectedObjectUrl = URL.createObjectURL(file);

  const image = document.createElement('img');
  image.src = selectedObjectUrl;
  image.alt = 'Vista previa de tu producto';

  uploadPreview.replaceChildren(image);
  uploadPreview.hidden = false;
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();

  if (generating) return;

  const message = input.value.trim();

  if (!message) {
    addMessage(
      'assistant',
      'Cuéntame qué producto o servicio quieres promocionar.'
    );
    return;
  }

  const attachedFile = selectedFile;

  addMessage('user', message);

  if (attachedFile) {
    addMessage('user', `📷 Fotografía adjunta: ${attachedFile.name}`);
  }

  setGenerating(true);

  const loadingMessage = addMessage(
    'assistant',
    'Estoy preparando tu anuncio. Gemma está creando el texto y FLUX está generando el diseño. Esto puede tardar un poco...'
  );

  input.value = '';

  try {
    const formData = new FormData();

    formData.append('message', message);
    formData.append('history', JSON.stringify(conversation));

    if (attachedFile) {
      formData.append('file', attachedFile);
    }

    const response = await fetch('/api/chat', {
      method: 'POST',
      body: formData
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(
        result.detail || 'No se pudo generar el anuncio.'
      );
    }

    if (!result.success || !result.image_data || !result.ad_copy) {
      throw new Error('La respuesta del servidor está incompleta.');
    }

    loadingMessage.remove();

    addMessage(
      'assistant',
      '¡Tu anuncio está listo! Puedes revisar la imagen y copiar el texto para publicarlo.'
    );

    conversation.push({
      role: 'user',
      content: message
    });

    conversation.push({
      role: 'assistant',
      content: result.ad_copy
    });

    showResult(result);
    clearSelectedFile();

  } catch (error) {
    loadingMessage.remove();

    addMessage(
      'assistant',
      `No pude completar la generación: ${error.message}`
    );

    console.error('Error de generación:', error);

  } finally {
    setGenerating(false);
  }
});

function showResult(result) {
  const image = document.createElement('img');

  image.src = result.image_data;
  image.alt = 'Anuncio publicitario generado con IA';
  image.className = 'generated-artwork';

  artwork.replaceChildren(image);

  adCopy.textContent = result.ad_copy;
  copyPanel.hidden = false;

  downloadBtn.href = result.image_data;
  downloadBtn.download = result.image_filename || 'anuncio.png';
  downloadBtn.classList.remove('disabled');
  downloadBtn.setAttribute('aria-disabled', 'false');

  if (pending) {
    pending.textContent = 'Anuncio generado';
  }
}

copyBtn.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(adCopy.textContent);
    copyBtn.textContent = 'Copiado';

    setTimeout(() => {
      copyBtn.textContent = 'Copiar';
    }, 2000);

  } catch {
    copyBtn.textContent = 'No disponible';
  }
});

resetBtn.addEventListener('click', resetSession);

function resetSession() {
  if (generating) return;

  conversation = [];
  input.value = '';
  clearSelectedFile();

  chat.replaceChildren();

  addMessage(
    'assistant',
    '¡Hola! Soy tu asistente publicitario. ¿Qué producto o servicio quieres promocionar? Cuéntame un poco y empezaremos a diseñar tu anuncio.'
  );

  artwork.replaceChildren();

  const placeholderIcon = document.createElement('div');
  placeholderIcon.className = 'placeholder-icon';
  placeholderIcon.textContent = '▧';

  const title = document.createElement('b');
  title.textContent = 'Tu anuncio aparecerá aquí';

  const description = document.createElement('p');
  description.textContent = 'Primero conversemos sobre lo que quieres promocionar.';

  artwork.append(placeholderIcon, title, description);

  copyPanel.hidden = true;
  adCopy.textContent = '';

  downloadBtn.removeAttribute('href');
  downloadBtn.removeAttribute('download');
  downloadBtn.classList.add('disabled');
  downloadBtn.setAttribute('aria-disabled', 'true');

  if (pending) {
    pending.textContent = 'En espera';
  }
}

window.addEventListener('pagehide', () => {
  if (selectedObjectUrl) {
    URL.revokeObjectURL(selectedObjectUrl);
  }
});
