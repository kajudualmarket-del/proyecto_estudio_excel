// frontend/assets/script.js
const API_BASE_URL = '/api';

// --- FUNCIONES DE AUTENTICACIÓN ---

function getAuthHeaders() {
    const token = localStorage.getItem('access_token');
    return {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
    };
}

// Redirige al login si no hay token (o viceversa si está en login.html y hay token)
function checkAuthAndRedirect() {
    const token = localStorage.getItem('access_token');
    const path = window.location.pathname;

    if (path.includes('login.html') || path === '/') {
        if (token) {
            window.location.href = 'index.html'; // Si estás logueado, ve al dashboard
        }
    } else {
        if (!token) {
            window.location.href = 'login.html'; // Si no estás logueado, ve al login
        }
    }
}

async function loginUser(username, password) { // Usa username
    const formBody = new URLSearchParams();
    formBody.append('username', username);
    formBody.append('password', password);

    const response = await fetch(`${API_BASE_URL}/token`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: formBody.toString()
    });

    if (response.ok) {
        const data = await response.json();
        localStorage.setItem('access_token', data.access_token);
        window.location.href = 'index.html';
    } else {
        const error = await response.json();
        showAlert('auth-card', error.detail || 'Error al iniciar sesión. Verifica tus credenciales.', 'error');
    }
}

async function registerUser(username, password) { // Usa username
    const response = await fetch(`${API_BASE_URL}/register`, {
        method: 'POST',
        // Cambiado el header, solo necesitamos Content-Type para esta ruta
        headers: {
             'Content-Type': 'application/json',
        }, 
        body: JSON.stringify({ username, password }) // Envía username
    });

    if (response.ok) {
        showAlert('auth-card', 'Registro exitoso. ¡Inicia sesión!', 'success');
        // Opcional: Cambiar a modo login automáticamente
        document.getElementById('switch-to-login').click(); 
    } else {
        const error = await response.json();
        showAlert('auth-card', error.detail || 'Error al registrar. Intenta con otro usuario.', 'error');
    }
}

function logoutUser() {
    localStorage.removeItem('access_token');
    window.location.href = 'login.html';
}

async function fetchUserData() {
    const response = await fetch(`${API_BASE_URL}/users/me/`, {
        method: 'GET',
        headers: getAuthHeaders()
    });

    if (response.ok) {
        const user = await response.json();
        // Muestra el username del usuario
        document.getElementById('user-display').textContent = `Hola, ${user.username} |`; 
        return user;
    } else {
        logoutUser(); // Si el token es inválido/expirado, redirige al login
    }
}

// --- FUNCIONES DE ALERTA Y UTILERÍA ---

function showAlert(parentSelector, message, type) {
    const parent = document.getElementById(parentSelector);
    let alertDiv = document.getElementById(`${parentSelector}-alert`);
    if (!alertDiv) {
        alertDiv = document.createElement('div');
        alertDiv.id = `${parentSelector}-alert`;
        parent.appendChild(alertDiv);
    }
    
    // Asumiendo que tenemos una alerta específica para login/register
    const errorAlert = document.getElementById('error-alert');
    const successAlert = document.getElementById('success-alert');

    if (errorAlert && successAlert) {
        errorAlert.style.display = 'none';
        successAlert.style.display = 'none';
        
        if (type === 'error') {
            errorAlert.textContent = message;
            errorAlert.style.display = 'block';
        } else if (type === 'success') {
            successAlert.textContent = message;
            successAlert.style.display = 'block';
        }
    } else {
        // Para alertas dentro del dashboard
        const dashboardAlert = document.getElementById('upload-alert');
        if (dashboardAlert) {
             dashboardAlert.className = `alert ${type}`;
             dashboardAlert.textContent = message;
             dashboardAlert.style.display = 'block';
             setTimeout(() => dashboardAlert.style.display = 'none', 5000);
        }
    }
}

// --- MANEJO DE ARCHIVO EXCEL Y CRUD ---

async function handleFileUpload(event) {
    event.preventDefault();
    const fileInput = document.getElementById('excel-file-input');
    const file = fileInput.files[0];

    if (!file) return;

    // Mostrar progreso y alerta
    const progressContainer = document.getElementById('progress-container');
    const progressBar = document.getElementById('upload-progress');
    const uploadAlert = document.getElementById('upload-alert');

    progressContainer.style.display = 'block';
    progressBar.style.width = '0%';
    progressBar.textContent = '0%';
    uploadAlert.style.display = 'none';

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch(`${API_BASE_URL}/upload/excel`, {
            method: 'POST',
            headers: {
                'Authorization': getAuthHeaders()['Authorization'],
            },
            body: formData
        });

        if (response.ok) {
            progressBar.style.width = '100%';
            progressBar.textContent = '100%';
            const data = await response.json();
            showAlert(null, data.message, 'success');
            await fetchAndDisplayData(); // Refrescar tabla
        } else {
            const error = await response.json();
            showAlert(null, error.detail || 'Error en la carga del archivo.', 'error');
        }
    } catch (error) {
        showAlert(null, 'ERROR de conexión: No se pudo conectar con el backend. Failed to fetch.', 'error');
    } finally {
        setTimeout(() => progressContainer.style.display = 'none', 1500);
        fileInput.value = ''; // Limpiar input de archivo
    }
}

async function fetchAndDisplayData() {
    const tableBody = document.querySelector('#data-table tbody');
    const noDataMsg = document.getElementById('no-data-msg');
    tableBody.innerHTML = '';
    
    try {
        const response = await fetch(`${API_BASE_URL}/data/`, {
            method: 'GET',
            headers: getAuthHeaders()
        });

        if (response.ok) {
            const data = await response.json();
            
            if (data.length === 0) {
                noDataMsg.style.display = 'block';
                return;
            }
            noDataMsg.style.display = 'none';

            data.forEach(item => {
                const row = tableBody.insertRow();
                const uploadDate = new Date(item.upload_date).toLocaleDateString();

                row.insertCell().textContent = item.id;
                row.insertCell().textContent = item.tema;
                row.insertCell().textContent = item.tiempo_dedicado;
                row.insertCell().textContent = item.que_se_aprendio.substring(0, 50) + '...'; // Vista previa
                row.insertCell().textContent = item.filename; // Usaremos el nombre del archivo como "Subido Por" por simplicidad
                row.insertCell().textContent = uploadDate;
                
                const actionsCell = row.insertCell();
                actionsCell.className = 'action-buttons';
                
                const editBtn = document.createElement('button');
                editBtn.className = 'btn small primary';
                editBtn.textContent = 'Editar';
                editBtn.onclick = () => openEditModal(item);
                
                const deleteBtn = document.createElement('button');
                deleteBtn.className = 'btn small danger';
                deleteBtn.textContent = 'Eliminar';
                deleteBtn.onclick = () => deleteData(item.id);
                
                actionsCell.appendChild(editBtn);
                actionsCell.appendChild(deleteBtn);
            });
        }
    } catch (error) {
        console.error("Error al cargar datos:", error);
    }
}

function openEditModal(item) {
    document.getElementById('edit-id').value = item.id;
    document.getElementById('edit-tema').value = item.tema;
    document.getElementById('edit-tiempo').value = item.tiempo_dedicado;
    document.getElementById('edit-aprendizaje').value = item.que_se_aprendio;
    document.getElementById('edit-enlaces').value = item.enlaces;
    document.getElementById('edit-sustentacion').value = item.sustentacion;
    
    document.getElementById('edit-modal').style.display = 'flex';
}

async function saveEdit(event) {
    event.preventDefault();
    const itemId = document.getElementById('edit-id').value;
    
    const updatedData = {
        tema: document.getElementById('edit-tema').value,
        tiempo_dedicado: document.getElementById('edit-tiempo').value,
        que_se_aprendio: document.getElementById('edit-aprendizaje').value,
        enlaces: document.getElementById('edit-enlaces').value,
        sustentacion: document.getElementById('edit-sustentacion').value
    };

    const response = await fetch(`${API_BASE_URL}/data/${itemId}`, {
        method: 'PUT',
        headers: getAuthHeaders(),
        body: JSON.stringify(updatedData)
    });

    if (response.ok) {
        showAlert(null, 'Registro actualizado con éxito.', 'success');
        document.getElementById('edit-modal').style.display = 'none';
        await fetchAndDisplayData();
    } else {
        const error = await response.json();
        showAlert(null, error.detail || 'Error al actualizar el registro.', 'error');
    }
}

async function deleteData(itemId) {
    if (!confirm(`¿Estás seguro de que quieres eliminar el registro con ID ${itemId}?`)) {
        return;
    }

    const response = await fetch(`${API_BASE_URL}/data/${itemId}`, {
        method: 'DELETE',
        headers: getAuthHeaders()
    });

    if (response.ok) {
        showAlert(null, `Registro ID ${itemId} eliminado con éxito.`, 'success');
        await fetchAndDisplayData();
    } else {
        const error = await response.json();
        showAlert(null, error.detail || 'Error al eliminar el registro.', 'error');
    }
}


// --- LÓGICA DE INICIO (Depende de la página) ---

document.addEventListener('DOMContentLoaded', () => {
    checkAuthAndRedirect();
    
    const path = window.location.pathname;

    if (path.includes('login.html') || path === '/') {
        // Lógica de la página de Login/Registro
        const loginForm = document.getElementById('login-form');
        const registerForm = document.getElementById('register-form');
        const switchToRegister = document.getElementById('switch-to-register');
        const switchToLogin = document.getElementById('switch-to-login');
        const switchToLoginFromRegister = document.getElementById('switch-to-login-from-register'); // NUEVO: Botón de atrás
        const loginMessage = document.getElementById('auth-message');
        const registerModeSection = document.querySelector('.switch-mode:nth-child(1)');
        const loginModeSection = document.querySelector('.switch-mode:nth-child(2)');


        // Evento de Login
        loginForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const username = document.getElementById('login-email').value; // Usa ID del input pero lo llama username
            const password = document.getElementById('login-password').value;
            loginUser(username, password);
        });

        // Evento de Registro
        registerForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const username = document.getElementById('register-email').value; // Usa ID del input pero lo llama username
            const password = document.getElementById('register-password').value;
            const confirmPassword = document.getElementById('register-confirm-password').value;

            if (password !== confirmPassword) {
                showAlert('auth-card', 'Las contraseñas no coinciden.', 'error');
                return;
            }
            registerUser(username, password);
        });

        // Cambiar a modo Registro
        switchToRegister.addEventListener('click', (e) => {
            e.preventDefault();
            loginForm.style.display = 'none';
            registerForm.style.display = 'flex';
            registerModeSection.style.display = 'none';
            loginModeSection.style.display = 'block';
            loginMessage.textContent = 'Crea una cuenta para empezar a gestionar tus datos.';
        });

        // Cambiar a modo Login
        switchToLogin.addEventListener('click', (e) => {
            e.preventDefault();
            loginForm.style.display = 'flex';
            registerForm.style.display = 'none';
            registerModeSection.style.display = 'block';
            loginModeSection.style.display = 'none';
            loginMessage.textContent = 'Inicia sesión para acceder a tu gestor de datos.';
        });
        
        // Función "Atrás" desde el formulario de registro (usa la misma lógica de switchToLogin)
        if (switchToLoginFromRegister) {
            switchToLoginFromRegister.addEventListener('click', (e) => {
                e.preventDefault();
                switchToLogin.click();
            });
        }

    } else if (path.includes('index.html')) {
        // Lógica de la página de Dashboard
        fetchUserData();
        fetchAndDisplayData();
        
        document.getElementById('logout-btn').addEventListener('click', logoutUser);
        document.getElementById('upload-form').addEventListener('submit', handleFileUpload);
        document.getElementById('edit-form').addEventListener('submit', saveEdit);
        document.getElementById('close-modal-btn').addEventListener('click', () => {
            document.getElementById('edit-modal').style.display = 'none';
        });
    }
});