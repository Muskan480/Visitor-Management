/**
 * App Logic
 * Handles login state, task CRUD operations, localStorage, and UI updates.
 */

// State
let tasks = [];
let currentUser = null;

// DOM Elements - Views
const loginView = document.getElementById('login-view');
const dashboardView = document.getElementById('dashboard-view');

// DOM Elements - Login
const loginForm = document.getElementById('login-form');
const usernameInput = document.getElementById('username');

// DOM Elements - Dashboard
const userDisplayName = document.getElementById('user-display-name');
const dateDisplay = document.getElementById('date-display');
const logoutBtn = document.getElementById('logout-btn');
const progressFill = document.getElementById('progress-fill');
const progressText = document.getElementById('progress-text');

// DOM Elements - Tasks
const addTaskForm = document.getElementById('add-task-form');
const newTaskInput = document.getElementById('new-task-input');
const taskList = document.getElementById('task-list');
const emptyState = document.getElementById('empty-state');

// Initialization
function init() {
    // Set current date
    const options = { weekday: 'long', month: 'short', day: 'numeric' };
    dateDisplay.textContent = new Date().toLocaleDateString('en-US', options);

    // Check if user is already logged in
    const storedUser = localStorage.getItem('focusUser');
    if (storedUser) {
        currentUser = storedUser;
        loadTasks();
        showDashboard();
    } else {
        showLogin();
    }
    
    setupEventListeners();
}

function setupEventListeners() {
    // Auth
    loginForm.addEventListener('submit', handleLogin);
    logoutBtn.addEventListener('click', handleLogout);

    // Tasks
    addTaskForm.addEventListener('submit', handleAddTask);
}

// Auth Handlers
function handleLogin(e) {
    e.preventDefault();
    const username = usernameInput.value.trim();
    if (!username) return;

    currentUser = username;
    localStorage.setItem('focusUser', currentUser);
    
    loadTasks();
    showDashboard();
    usernameInput.value = ''; // clear for next time
    document.getElementById('password').value = '';
}

function handleLogout() {
    currentUser = null;
    localStorage.removeItem('focusUser');
    showLogin();
}

// View Switches
function showDashboard() {
    loginView.classList.add('hidden');
    dashboardView.classList.remove('hidden');
    userDisplayName.textContent = currentUser;
    renderTasks();
}

function showLogin() {
    dashboardView.classList.add('hidden');
    loginView.classList.remove('hidden');
}

// Task Management
function loadTasks() {
    const storedTasks = localStorage.getItem(`focusTasks_${currentUser}`);
    if (storedTasks) {
        tasks = JSON.parse(storedTasks);
    } else {
        tasks = []; // Start fresh for new user
    }
}

function saveTasks() {
    localStorage.setItem(`focusTasks_${currentUser}`, JSON.stringify(tasks));
}

function handleAddTask(e) {
    e.preventDefault();
    const text = newTaskInput.value.trim();
    if (!text) return;

    const newTask = {
        id: Date.now().toString(),
        text: text,
        completed: false
    };

    tasks.unshift(newTask); // Add to beginning of array
    saveTasks();
    renderTasks();
    
    newTaskInput.value = '';
}

function toggleTaskComplete(id) {
    const taskIndex = tasks.findIndex(t => t.id === id);
    if (taskIndex > -1) {
        tasks[taskIndex].completed = !tasks[taskIndex].completed;
        saveTasks();
        renderTasks();
    }
}

function deleteTask(id) {
    tasks = tasks.filter(t => t.id !== id);
    saveTasks();
    renderTasks();
}

// Rendering
function renderTasks() {
    taskList.innerHTML = '';
    
    if (tasks.length === 0) {
        emptyState.classList.remove('hidden');
    } else {
        emptyState.classList.add('hidden');
        
        tasks.forEach(task => {
            const li = document.createElement('li');
            li.className = `task-item ${task.completed ? 'completed' : ''}`;
            
            li.innerHTML = `
                <div class="task-content" onclick="toggleTaskComplete('${task.id}')">
                    <div class="checkbox">
                        <i class="fa-solid fa-check"></i>
                    </div>
                    <span class="task-text">${escapeHTML(task.text)}</span>
                </div>
                <div class="task-actions">
                    <button class="btn-icon btn-delete" onclick="deleteTask('${task.id}')" title="Delete task">
                        <i class="fa-solid fa-trash-can"></i>
                    </button>
                </div>
            `;
            
            taskList.appendChild(li);
        });
    }

    updateProgress();
}

function updateProgress() {
    if (tasks.length === 0) {
        progressFill.style.width = '0%';
        progressText.textContent = '0%';
        return;
    }

    const completedTasks = tasks.filter(t => t.completed).length;
    const percentage = Math.round((completedTasks / tasks.length) * 100);
    
    progressFill.style.width = `${percentage}%`;
    progressText.textContent = `${percentage}%`;
}

// Utility: Prevent XSS
function escapeHTML(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// Start app
init();
