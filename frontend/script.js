// frontend/script.js

// --- CONFIGURACIÓN ---
// ¡CAMBIA ESTA URL CUANDO DESPLEGUES EN EC2!
// Para pruebas locales: const API_BASE_URL = "http://127.0.0.1:5000";
// Para EC2: const API_BASE_URL = "http://<TU-IP-PUBLICA-EC2>:5000";
const API_BASE_URL = "http://100.55.87.205:5000";

// --- FUNCIONES DE AYUDA PARA LLAMAR A LA API ---
async function apiCall(endpoint, method = 'GET', body = null) {
    const options = {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        },
    };
    
    if (body) {
        options.body = JSON.stringify(body);
    }

    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.message || `Error HTTP: ${response.status}`);
        }
        
        return data;
    } catch (error) {
        console.error(`Error en la llamada a ${endpoint}:`, error);
        alert(`❌ Error: ${error.message}`);
        throw error;
    }
}

// --- FUNCIONES PRINCIPALES DE LA UI ---
async function loadMovements(monthFilter = '') {
    let url = '/movements';
    if (monthFilter) {
        url += `?month=${monthFilter}`;
    }
    
    try {
        const data = await apiCall(url);
        const movements = data.data;
        displayMovements(movements);
        await updateBalance();
    } catch (error) {
        console.error("Error cargando movimientos:", error);
    }
}

function displayMovements(movements) {
    const tableBody = document.querySelector('#movements-table tbody');
    if (!tableBody) return;
    
    tableBody.innerHTML = '';
    
    if (movements.length === 0) {
        const row = tableBody.insertRow();
        const cell = row.insertCell(0);
        cell.colSpan = 4;
        cell.textContent = 'No hay movimientos registrados';
        cell.style.textAlign = 'center';
        cell.style.padding = '20px';
        return;
    }
    
    movements.forEach(mov => {
        const row = tableBody.insertRow();
        row.insertCell(0).textContent = mov.date;
        row.insertCell(1).textContent = mov.category;
        
        const tipoCell = row.insertCell(2);
        tipoCell.textContent = mov.type === 'ingreso' ? '💰 Ingreso' : '💸 Egreso';
        tipoCell.style.color = mov.type === 'ingreso' ? '#4caf50' : '#f44336';
        tipoCell.style.fontWeight = 'bold';
        
        const montoCell = row.insertCell(3);
        montoCell.textContent = `$${mov.amount.toFixed(2)}`;
        montoCell.style.color = mov.type === 'ingreso' ? '#4caf50' : '#f44336';
        montoCell.style.fontWeight = 'bold';
    });
}

async function updateBalance() {
    try {
        const data = await apiCall('/balance');
        const balanceData = data.data;
        
        const balanceSpan = document.getElementById('total-balance');
        const ingresosSpan = document.getElementById('total-ingresos');
        const egresosSpan = document.getElementById('total-egresos');
        
        if (balanceSpan) {
            balanceSpan.textContent = `$${balanceData.balance.toFixed(2)}`;
            balanceSpan.style.color = balanceData.balance >= 0 ? '#4caf50' : '#f44336';
        }
        if (ingresosSpan) ingresosSpan.textContent = `$${balanceData.ingresos.toFixed(2)}`;
        if (egresosSpan) egresosSpan.textContent = `$${balanceData.egresos.toFixed(2)}`;
    } catch (error) {
        console.error("Error actualizando balance:", error);
    }
}

async function addMovement(event) {
    event.preventDefault();
    
    const type = document.getElementById('type').value;
    const category = document.getElementById('category').value;
    const amount = parseFloat(document.getElementById('amount').value);
    const date = document.getElementById('date').value;
    
    if (!type || !category || isNaN(amount) || !date) {
        alert('⚠️ Por favor, completa todos los campos correctamente.');
        return;
    }
    
    if (amount <= 0) {
        alert('⚠️ El monto debe ser un número positivo.');
        return;
    }
    
    const newMovement = { type, category, amount, date };
    
    try {
        await apiCall('/movements', 'POST', newMovement);
        
        const monthFilter = document.getElementById('month-filter')?.value || '';
        await loadMovements(monthFilter);
        
        document.getElementById('movement-form').reset();
        document.getElementById('date').valueAsDate = new Date();
        
        alert('✅ Movimiento agregado correctamente');
    } catch (error) {
        console.error("Error agregando movimiento:", error);
    }
}

async function deleteLastMovement() {
    if (confirm('🗑️ ¿Estás seguro de que quieres eliminar el último movimiento?')) {
        try {
            await apiCall('/movements/last', 'DELETE');
            
            const monthFilter = document.getElementById('month-filter')?.value || '';
            await loadMovements(monthFilter);
            
            alert('✅ Último movimiento eliminado correctamente');
        } catch (error) {
            console.error("Error eliminando último movimiento:", error);
        }
    }
}

async function deleteAllMovements() {
    if (confirm('⚠️ ¡CUIDADO! Esto eliminará TODOS los movimientos y creará un backup en S3. ¿Estás seguro?')) {
        try {
            const result = await apiCall('/movements', 'DELETE');
            
            const monthFilter = document.getElementById('month-filter')?.value || '';
            await loadMovements(monthFilter);
            
            alert('✅ ' + result.message);
        } catch (error) {
            console.error("Error eliminando todos los movimientos:", error);
        }
    }
}

// --- CONFIGURAR EVENT LISTENERS ---
document.addEventListener('DOMContentLoaded', () => {
    // Cargar movimientos al inicio
    loadMovements();
    
    // Configurar fecha por defecto al día actual
    const dateInput = document.getElementById('date');
    if (dateInput) {
        dateInput.valueAsDate = new Date();
    }
    
    // Asignar eventos a los botones
    const addButton = document.getElementById('add-movement-btn');
    if (addButton) addButton.addEventListener('click', addMovement);
    
    const deleteLastButton = document.getElementById('delete-last-btn');
    if (deleteLastButton) deleteLastButton.addEventListener('click', deleteLastMovement);
    
    const deleteAllButton = document.getElementById('delete-all-btn');
    if (deleteAllButton) deleteAllButton.addEventListener('click', deleteAllMovements);
    
    const filterMonthInput = document.getElementById('month-filter');
    if (filterMonthInput) {
        filterMonthInput.addEventListener('change', (e) => {
            loadMovements(e.target.value);
        });
    }
    
    // Permitir presionar Enter en el formulario
    const form = document.getElementById('movement-form');
    if (form) {
        form.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                addMovement(e);
            }
        });
    }
});