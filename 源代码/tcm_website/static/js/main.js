// 全局变量
let currentUser = null;
let currentToken = null;
let currentSection = 'home';
let testAnswers = {};
let currentQuestionIndex = 0;
let questions = [];
let userGender = null;
let testStarted = false;
let editingCheckinId = null;

// DOM元素
document.addEventListener('DOMContentLoaded', function () {
    // 初始化
    initNavigation();
    initAuth();
    loadHomeStats();
    loadPopularArticles();

    // 检查本地存储中的token
    const savedToken = localStorage.getItem('tcm_token');
    if (savedToken) {
        currentToken = savedToken;
        fetchUserInfo();
    }

    // 设置今日日期为打卡默认日期
    const today = new Date().toISOString().split('T')[0];
    const checkinDateInput = document.getElementById('checkin-date');
    if (checkinDateInput) {
        checkinDateInput.value = today;
    }

    // 初始化密码显示/隐藏功能
    initPasswordToggle();

    // 初始化性别选择
    initGenderSelection();
});

// 初始化导航
function initNavigation() {
    // 导航链接点击事件
    document.querySelectorAll('.nav-links a').forEach(link => {
        link.addEventListener('click', function (e) {
            e.preventDefault();
            const href = this.getAttribute('href');
            if (href && href.startsWith('#')) {
                const target = href.substring(1);
                showSection(target);

                // 移动端菜单切换
                const navLinks = document.querySelector('.nav-links');
                navLinks.classList.remove('active');
            }
        });
    });

    // 用户菜单
    const userMenu = document.getElementById('user-menu');
    if (userMenu) {
        const dropdownMenu = userMenu.querySelector('.dropdown-menu');
        const userLink = userMenu.querySelector('.user-link');

        if (userLink && dropdownMenu) {
            userLink.addEventListener('click', function (e) {
                e.preventDefault();
                dropdownMenu.style.display = dropdownMenu.style.display === 'block' ? 'none' : 'block';
            });
        }

        // 点击其他地方关闭下拉菜单
        document.addEventListener('click', function (e) {
            if (!userMenu.contains(e.target)) {
                if (dropdownMenu) {
                    dropdownMenu.style.display = 'none';
                }
            }
        });
    }

    // 用户中心内部菜单
    document.querySelectorAll('.user-menu a').forEach(link => {
        link.addEventListener('click', function (e) {
            e.preventDefault();
            const target = this.getAttribute('href').substring(1);

            // 更新活动状态
            document.querySelectorAll('.user-menu a').forEach(a => {
                a.classList.remove('active');
            });
            this.classList.add('active');

            // 显示对应的用户部分
            showUserSection(target);
        });
    });

    // 快捷链接
    document.querySelectorAll('.quick-link').forEach(link => {
        link.addEventListener('click', function (e) {
            e.preventDefault();
            const href = this.getAttribute('href');
            if (href && href.startsWith('#')) {
                const target = href.substring(1);
                showSection(target);
            }
        });
    });

    // 选项卡按钮
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', function () {
            const category = this.getAttribute('data-category');

            // 更新活动状态
            document.querySelectorAll('.tab-btn').forEach(b => {
                b.classList.remove('active');
            });
            this.classList.add('active');

            // 加载对应分类的文章
            loadArticles(1, category);
        });
    });

    // 收藏选项卡
    document.querySelectorAll('.fav-tab').forEach(tab => {
        tab.addEventListener('click', function () {
            const type = this.getAttribute('data-type');

            // 更新活动状态
            document.querySelectorAll('.fav-tab').forEach(t => {
                t.classList.remove('active');
            });
            this.classList.add('active');

            // 加载对应类型的收藏
            loadFavorites(type);
        });
    });

    // 移动端菜单切换
    document.querySelector('.menu-toggle')?.addEventListener('click', function () {
        const navLinks = document.querySelector('.nav-links');
        navLinks.classList.toggle('active');
    });

    // 开始测试按钮事件
    document.getElementById('start-test-btn')?.addEventListener('click', function () {
        startConstitutionTest();
    });

    // 性别选择按钮事件
    document.getElementById('select-male')?.addEventListener('click', function () {
        selectGender('male');
    });

    document.getElementById('select-female')?.addEventListener('click', function () {
        selectGender('female');
    });
}

// 初始化性别选择
function initGenderSelection() {
    const genderOptions = document.querySelectorAll('.gender-option');
    genderOptions.forEach(option => {
        option.addEventListener('click', function () {
            // 移除其他选项的选中状态
            genderOptions.forEach(opt => opt.classList.remove('selected'));
            // 添加当前选项的选中状态
            this.classList.add('selected');
            // 更新隐藏的输入框
            const genderValue = this.getAttribute('data-value');
            document.getElementById('register-gender').value = genderValue;
        });
    });
}

// 显示指定部分
function showSection(sectionId) {
    // 隐藏所有部分
    document.querySelectorAll('.section').forEach(section => {
        section.classList.remove('active');
    });

    // 显示目标部分
    const targetSection = document.getElementById(sectionId);
    if (targetSection) {
        targetSection.classList.add('active');
        currentSection = sectionId;

        // 滚动到顶部
        window.scrollTo(0, 0);

        // 根据部分加载内容
        switch (sectionId) {
            case 'home':
                loadHomeStats();
                loadPopularArticles();
                break;
            case 'medicines':
                loadMedicines(1);
                break;
            case 'acupoints':
                loadAcupoints(1);
                break;
            case 'articles':
                loadArticles(1);
                break;
            case 'test':
                resetTestState();
                break;
            case 'checkin':
                if (currentUser) {
                    loadCheckinStats();
                    loadRecentCheckins();
                    resetCheckinForm(); // 重置打卡表单
                } else {
                    showAuthModal();
                    showSection('home');
                }
                break;
            case 'user':
                if (currentUser) {
                    showUserSection('profile');
                    loadUserProfile();
                } else {
                    showAuthModal();
                    showSection('home');
                }
                break;
        }
    }
}

// 重置测试状态
function resetTestState() {
    testStarted = false;
    userGender = null;
    testAnswers = {};
    currentQuestionIndex = 0;
    questions = [];

    // 显示开始测试按钮
    const testStart = document.getElementById('test-start');
    const genderSelection = document.getElementById('gender-selection');
    const testContainer = document.getElementById('test-container');
    const testResult = document.getElementById('test-result');

    if (testStart) testStart.style.display = 'block';
    if (genderSelection) genderSelection.style.display = 'none';
    if (testContainer) testContainer.style.display = 'none';
    if (testResult) testResult.style.display = 'none';
}

// 开始体质测试
function startConstitutionTest() {
    if (!currentUser) {
        showAuthModal();
        return;
    }

    // 检查用户是否有性别信息
    if (currentUser.gender && currentUser.gender !== 'unknown') {
        // 用户已有性别，直接开始测试
        userGender = currentUser.gender;
        document.getElementById('test-start').style.display = 'none';
        document.getElementById('test-container').style.display = 'block';
        loadConstitutionTest();
    } else {
        // 用户没有性别信息，显示性别选择
        document.getElementById('test-start').style.display = 'none';
        document.getElementById('gender-selection').style.display = 'block';
    }
}

// 选择性别
function selectGender(gender) {
    userGender = gender;

    // 如果用户已登录，更新用户性别
    if (currentUser && currentUser.id) {
        updateUserGender(gender);
    }

    // 隐藏性别选择，显示测试容器
    document.getElementById('gender-selection').style.display = 'none';
    document.getElementById('test-container').style.display = 'block';

    // 加载测试问题
    loadConstitutionTest();
}

// 更新用户性别
async function updateUserGender(gender) {
    try {
        const response = await fetch('/api/user', {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                gender: gender
            })
        });

        const data = await response.json();

        if (response.ok) {
            // 更新当前用户数据
            currentUser.gender = gender;
            console.log('用户性别已更新为:', gender);
        } else {
            console.warn('更新用户性别失败:', data.message);
        }
    } catch (error) {
        console.error('更新用户性别错误:', error);
    }
}

// 显示用户部分
function showUserSection(sectionId) {
    // 隐藏所有用户部分
    document.querySelectorAll('.user-section').forEach(section => {
        section.classList.remove('active');
    });

    // 显示目标部分
    const targetSection = document.getElementById(sectionId);
    if (targetSection) {
        targetSection.classList.add('active');

        // 加载对应部分的数据
        switch (sectionId) {
            case 'favorites':
                loadFavorites('medicine');
                break;
            case 'history':
                loadTestHistory();
                break;
        }
    }
}

// 初始化认证相关
function initAuth() {
    // 登录/注册链接点击事件
    document.getElementById('login-link')?.addEventListener('click', function (e) {
        e.preventDefault();
        showAuthModal('login');
    });

    document.getElementById('register-link')?.addEventListener('click', function (e) {
        e.preventDefault();
        showAuthModal('register');
    });

    // 忘记密码链接 - 修改为显示重置密码模态框
    document.getElementById('forgot-password')?.addEventListener('click', function (e) {
        e.preventDefault();
        showResetPasswordModal();
    });

    // 退出登录
    document.getElementById('logout-link')?.addEventListener('click', function (e) {
        e.preventDefault();
        logout();
    });

    // 关闭模态框
    document.querySelectorAll('.close-modal').forEach(closeBtn => {
        closeBtn.addEventListener('click', function () {
            document.querySelectorAll('.modal').forEach(modal => {
                modal.classList.remove('active');
            });
        });
    });

    // 点击模态框外部关闭
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', function (e) {
            if (e.target === this) {
                this.classList.remove('active');
            }
        });
    });

    // 认证选项卡切换
    document.querySelectorAll('.auth-tab').forEach(tab => {
        tab.addEventListener('click', function () {
            const tabName = this.getAttribute('data-tab');

            // 更新活动状态
            document.querySelectorAll('.auth-tab').forEach(t => {
                t.classList.remove('active');
            });
            this.classList.add('active');

            // 显示对应表单
            document.querySelectorAll('.auth-form').forEach(form => {
                form.classList.remove('active');
            });
            const targetForm = document.getElementById(`${tabName}-form`);
            if (targetForm) {
                targetForm.classList.add('active');
            }

            // 重置性别选择
            if (tabName === 'register') {
                document.querySelectorAll('.gender-option').forEach(opt => {
                    opt.classList.remove('selected');
                });
                const registerGender = document.getElementById('register-gender');
                if (registerGender) {
                    registerGender.value = '';
                }
            }
        });
    });

    // 登录表单提交
    document.getElementById('login-form')?.addEventListener('submit', function (e) {
        e.preventDefault();
        const username = document.getElementById('login-username').value;
        const password = document.getElementById('login-password').value;

        if (!username || !password) {
            showNotification('请输入用户名和密码', 'warning');
            return;
        }

        login(username, password);
    });

    // 注册表单提交
    document.getElementById('register-form')?.addEventListener('submit', function (e) {
        e.preventDefault();
        const username = document.getElementById('register-username').value;
        const email = document.getElementById('register-email').value;
        const password = document.getElementById('register-password').value;
        const confirmPassword = document.getElementById('confirm-register-password').value;
        const phone = document.getElementById('register-phone').value;
        const gender = document.getElementById('register-gender').value;

        // 验证必填字段
        if (!username || !email || !password || !gender) {
            showNotification('请填写所有必填字段', 'warning');
            return;
        }

        // 验证密码
        if (password !== confirmPassword) {
            showNotification('两次输入的密码不一致', 'error');
            return;
        }

        // 验证密码长度
        if (password.length < 6) {
            showNotification('密码长度至少为6位', 'warning');
            return;
        }

        register(username, password, email, phone, gender);
    });

    // 个人资料表单提交
    document.getElementById('profile-form')?.addEventListener('submit', function (e) {
        e.preventDefault();
        updateProfile();
    });

    // 密码修改表单提交
    document.getElementById('password-form')?.addEventListener('submit', function (e) {
        e.preventDefault();
        const currentPassword = document.getElementById('current-password').value;
        const newPassword = document.getElementById('new-password').value;
        const confirmPassword = document.getElementById('confirm-password').value;

        if (!currentPassword || !newPassword) {
            showNotification('请填写密码', 'warning');
            return;
        }

        if (newPassword !== confirmPassword) {
            showNotification('两次输入的新密码不一致', 'error');
            return;
        }

        changePassword(currentPassword, newPassword);
    });

    // 打卡表单提交 - 修改为支持编辑
    document.getElementById('checkin-form')?.addEventListener('submit', function (e) {
        e.preventDefault();
        if (editingCheckinId) {
            updateCheckin(editingCheckinId);
        } else {
            submitCheckin();
        }
    });

    // 搜索功能
    document.getElementById('search-medicines')?.addEventListener('click', function () {
        loadMedicines(1);
    });

    document.getElementById('search-acupoints')?.addEventListener('click', function () {
        loadAcupoints(1);
    });

    document.getElementById('search-articles')?.addEventListener('click', function () {
        loadArticles(1);
    });

    // 搜索框回车事件
    document.getElementById('medicine-search')?.addEventListener('keypress', function (e) {
        if (e.key === 'Enter') {
            loadMedicines(1);
        }
    });

    document.getElementById('acupoint-search')?.addEventListener('keypress', function (e) {
        if (e.key === 'Enter') {
            loadAcupoints(1);
        }
    });

    document.getElementById('article-search')?.addEventListener('keypress', function (e) {
        if (e.key === 'Enter') {
            loadArticles(1);
        }
    });

    // 排序选项变化事件
    document.getElementById('article-sort')?.addEventListener('change', function () {
        loadArticles(1);
    });

    // 季节筛选变化事件
    document.getElementById('article-season')?.addEventListener('change', function () {
        loadArticles(1);
    });

    // 提交测试按钮事件
    document.getElementById('submit-test')?.addEventListener('click', function () {
        submitConstitutionTest();
    });

    // 重置密码表单提交
    document.getElementById('reset-password-form')?.addEventListener('submit', function (e) {
        e.preventDefault();
        resetPassword();
    });
}

// 初始化密码显示/隐藏功能 - 修正版
function initPasswordToggle() {
    // 使用事件委托
    document.addEventListener('click', function (e) {
        if (e.target.closest('.toggle-password')) {
            const button = e.target.closest('.toggle-password');
            const targetId = button.getAttribute('data-target');
            const input = document.getElementById(targetId);

            if (input) {
                const type = input.getAttribute('type') === 'password' ? 'text' : 'password';
                input.setAttribute('type', type);

                const icon = button.querySelector('i');
                if (icon) {
                    if (type === 'password') {
                        icon.classList.remove('fa-eye-slash');
                        icon.classList.add('fa-eye');
                    } else {
                        icon.classList.remove('fa-eye');
                        icon.classList.add('fa-eye-slash');
                    }
                }
            }
        }
    });
}

// 显示认证模态框
function showAuthModal(tab = 'login') {
    const modal = document.getElementById('auth-modal');
    if (modal) {
        modal.classList.add('active');

        // 设置默认选项卡
        document.querySelectorAll('.auth-tab').forEach(t => {
            t.classList.remove('active');
            if (t.getAttribute('data-tab') === tab) {
                t.classList.add('active');
            }
        });

        document.querySelectorAll('.auth-form').forEach(form => {
            form.classList.remove('active');
            if (form.id === `${tab}-form`) {
                form.classList.add('active');
            }
        });

        // 清除表单
        if (tab === 'login') {
            const loginForm = document.getElementById('login-form');
            if (loginForm) loginForm.reset();
        } else {
            const registerForm = document.getElementById('register-form');
            if (registerForm) registerForm.reset();
            // 重置性别选择
            document.querySelectorAll('.gender-option').forEach(opt => {
                opt.classList.remove('selected');
            });
            const registerGender = document.getElementById('register-gender');
            if (registerGender) {
                registerGender.value = '';
            }
        }
    }
}

// 显示重置密码模态框
function showResetPasswordModal() {
    const modal = document.getElementById('reset-password-modal');
    if (modal) {
        modal.classList.add('active');
        const resetEmail = document.getElementById('reset-email');
        if (resetEmail) {
            resetEmail.value = '';
        }
    } else {
        // 如果模态框不存在，创建它
        createResetPasswordModal();
        showResetPasswordModal();
    }
}

// 创建重置密码模态框
function createResetPasswordModal() {
    const modalHTML = `
        <div id="reset-password-modal" class="modal">
            <div class="modal-content">
                <span class="close-modal">&times;</span>
                <h3>重置密码</h3>
                <form id="reset-password-form">
                    <div class="form-group">
                        <label for="reset-email">请输入您的邮箱地址</label>
                        <input type="email" id="reset-email" required placeholder="请输入注册时使用的邮箱">
                    </div>
                    <button type="submit" class="btn-primary">发送重置链接</button>
                </form>
                <p style="margin-top: 15px; font-size: 0.9rem; color: var(--text-light);">
                    系统将向您的邮箱发送密码重置链接，请注意查收。
                </p>
            </div>
        </div>
    `;

    document.body.insertAdjacentHTML('beforeend', modalHTML);

    // 为新模态框添加事件
    const modal = document.getElementById('reset-password-modal');
    const closeBtn = modal.querySelector('.close-modal');

    closeBtn.addEventListener('click', function () {
        modal.classList.remove('active');
    });

    modal.addEventListener('click', function (e) {
        if (e.target === this) {
            this.classList.remove('active');
        }
    });

    document.getElementById('reset-password-form').addEventListener('submit', function (e) {
        e.preventDefault();
        resetPassword();
    });
}

// 显示详情模态框
function showDetailModal(content) {
    const modal = document.getElementById('detail-modal');
    const contentDiv = document.getElementById('detail-content');
    if (modal && contentDiv) {
        contentDiv.innerHTML = content;
        modal.classList.add('active');
    }
}

// 显示通知
function showNotification(message, type = 'info') {
    // 移除现有的通知
    const existingNotification = document.querySelector('.notification');
    if (existingNotification) {
        existingNotification.remove();
    }

    // 创建通知元素
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <span>${message}</span>
        <button class="notification-close">&times;</button>
    `;

    // 添加关闭按钮事件
    notification.querySelector('.notification-close').addEventListener('click', function () {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => notification.remove(), 300);
    });

    // 自动消失
    setTimeout(() => {
        if (notification.parentNode) {
            notification.style.animation = 'slideOut 0.3s ease-out';
            setTimeout(() => notification.remove(), 300);
        }
    }, 5000);

    // 添加到页面
    document.body.appendChild(notification);
}

// 用户注册
async function register(username, password, email, phone) {
    try {
        // 获取性别
        const gender = document.getElementById('register-gender')?.value;

        if (!gender) {
            showNotification('请选择性别', 'warning');
            return;
        }

        // 验证邮箱格式
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(email)) {
            showNotification('请输入有效的邮箱地址', 'warning');
            return;
        }

        // 验证密码长度
        if (password.length < 6) {
            showNotification('密码长度至少6位', 'warning');
            return;
        }

        showNotification('正在注册...', 'info');

        const response = await fetch('/api/register', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                username,
                password,
                email,
                phone: phone || '',
                gender: gender
            })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('注册成功！', 'success');
            currentToken = data.token;
            localStorage.setItem('tcm_token', data.token);

            // 关闭模态框
            const authModal = document.getElementById('auth-modal');
            if (authModal) {
                authModal.classList.remove('active');
            }

            // 更新用户界面
            updateUserUI(data.user);

            // 清除表单
            const registerForm = document.getElementById('register-form');
            if (registerForm) registerForm.reset();

            // 自动登录
            fetchUserInfo();
        } else {
            showNotification(`注册失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('注册错误:', error);
        showNotification('注册过程中发生错误，请稍后再试。', 'error');
    }
}

// 用户登录
async function login(username, password) {
    try {
        showNotification('正在登录...', 'info');

        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                username,
                password
            })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('登录成功！', 'success');
            currentToken = data.token;
            localStorage.setItem('tcm_token', data.token);

            // 关闭模态框
            const authModal = document.getElementById('auth-modal');
            if (authModal) {
                authModal.classList.remove('active');
            }

            // 更新用户界面
            updateUserUI(data.user);

            // 清除表单
            const loginForm = document.getElementById('login-form');
            if (loginForm) loginForm.reset();
        } else {
            showNotification(`登录失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('登录错误:', error);
        showNotification('登录过程中发生错误，请稍后再试。', 'error');
    }
}

// 获取用户信息
async function fetchUserInfo() {
    try {
        const response = await fetch('/api/user', {
            method: 'GET',
            headers: {
                'Authorization': `Bearer ${currentToken}`
            }
        });

        if (response.ok) {
            const data = await response.json();
            updateUserUI(data);
        } else {
            // token无效，清除
            localStorage.removeItem('tcm_token');
            currentToken = null;
        }
    } catch (error) {
        console.error('获取用户信息错误:', error);
    }
}

// 更新用户界面
function updateUserUI(userData) {
    currentUser = userData;

    // 更新导航栏
    const usernameDisplay = document.getElementById('username-display');
    const sidebarUsername = document.getElementById('sidebar-username');
    const sidebarConstitution = document.getElementById('sidebar-constitution');
    const profileConstitution = document.getElementById('profile-constitution');
    const userMenu = document.getElementById('user-menu');
    const authLinks = document.getElementById('auth-links');

    if (usernameDisplay) usernameDisplay.textContent = userData.username;
    if (sidebarUsername) sidebarUsername.textContent = userData.username;

    if (userData.constitution_type && sidebarConstitution) {
        sidebarConstitution.textContent = `体质: ${userData.constitution_type}`;
    }

    if (userData.constitution_type && profileConstitution) {
        profileConstitution.value = userData.constitution_type;
    }

    // 显示用户菜单，隐藏登录/注册链接
    if (userMenu) userMenu.style.display = 'block';
    if (authLinks) authLinks.style.display = 'none';
}

// 退出登录
function logout() {
    if (!confirm('确定要退出登录吗？')) {
        return;
    }

    currentUser = null;
    currentToken = null;
    localStorage.removeItem('tcm_token');

    // 更新导航栏
    const usernameDisplay = document.getElementById('username-display');
    const userMenu = document.getElementById('user-menu');
    const authLinks = document.getElementById('auth-links');

    if (usernameDisplay) usernameDisplay.textContent = '未登录';
    if (userMenu) userMenu.style.display = 'none';
    if (authLinks) authLinks.style.display = 'block';

    // 如果当前在用户中心或打卡页面，跳转到首页
    if (currentSection === 'user' || currentSection === 'checkin') {
        showSection('home');
    }

    showNotification('已退出登录', 'success');
}

// 更新个人资料
async function updateProfile() {
    const username = document.getElementById('profile-username').value;
    const email = document.getElementById('profile-email').value;
    const phone = document.getElementById('profile-phone').value;
    const gender = document.getElementById('profile-gender').value;

    if (!username || !email || !gender) {
        showNotification('请填写必填字段（用户名、邮箱、性别）', 'warning');
        return;
    }

    try {
        const response = await fetch('/api/user', {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                username,
                email,
                phone,
                gender
            })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('个人资料更新成功！', 'success');
            // 更新当前用户数据
            currentUser.username = username;
            currentUser.email = email;
            currentUser.phone = phone;
            currentUser.gender = gender;

            // 更新显示
            const usernameDisplay = document.getElementById('username-display');
            const sidebarUsername = document.getElementById('sidebar-username');

            if (usernameDisplay) usernameDisplay.textContent = username;
            if (sidebarUsername) sidebarUsername.textContent = username;
        } else {
            showNotification(`更新失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('更新个人资料错误:', error);
        showNotification('更新过程中发生错误，请稍后再试。', 'error');
    }
}

// 修改密码
async function changePassword(currentPassword, newPassword) {
    try {
        const response = await fetch('/api/password/change', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                current_password: currentPassword,
                new_password: newPassword
            })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('密码修改成功！', 'success');
            const passwordForm = document.getElementById('password-form');
            if (passwordForm) passwordForm.reset();
        } else {
            showNotification(`修改失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('修改密码错误:', error);
        showNotification('修改过程中发生错误，请稍后再试。', 'error');
    }
}

// 重置密码
async function resetPassword() {
    const email = document.getElementById('reset-email').value;

    if (!email) {
        showNotification('请输入邮箱地址', 'warning');
        return;
    }

    try {
        showNotification('正在处理密码重置请求...', 'info');

        // 这里应该调用后端API，但为了简单，我们模拟一个成功响应
        // 在实际应用中，应该发送到后端处理
        setTimeout(() => {
            showNotification(`密码重置链接已发送到 ${email}，请查收邮件并按照提示操作。`, 'success');
            const resetModal = document.getElementById('reset-password-modal');
            if (resetModal) resetModal.classList.remove('active');
            const resetForm = document.getElementById('reset-password-form');
            if (resetForm) resetForm.reset();
        }, 1500);

        // 实际应该使用的代码：
        // const response = await fetch('/api/password/reset', {
        //     method: 'POST',
        //     headers: {
        //         'Content-Type': 'application/json'
        //     },
        //     body: JSON.stringify({ email: email })
        // });

        // const data = await response.json();

        // if (response.ok) {
        //     showNotification(`密码重置链接已发送到 ${email}，请查收邮件并按照提示操作。`, 'success');
        //     document.getElementById('reset-password-modal').classList.remove('active');
        //     document.getElementById('reset-password-form').reset();
        // } else {
        //     showNotification(`重置失败: ${data.message}`, 'error');
        // }

    } catch (error) {
        console.error('重置密码错误:', error);
        showNotification('重置过程中发生错误，请稍后再试。', 'error');
    }
}

// 加载首页统计
async function loadHomeStats() {
    try {
        const response = await fetch('/api/home/stats');
        const data = await response.json();

        if (response.ok && data.stats) {
            const medicineCount = document.getElementById('medicine-count');
            const acupointCount = document.getElementById('acupoint-count');
            const articleCount = document.getElementById('article-count');

            if (medicineCount) {
                medicineCount.textContent = data.stats.medicine_count || 0;
            }
            if (acupointCount) {
                acupointCount.textContent = data.stats.acupoint_count || 0;
            }
            if (articleCount) {
                articleCount.textContent = data.stats.article_count || 0;
            }
        }
    } catch (error) {
        console.error('加载首页统计错误:', error);
        // 显示默认值
        const medicineCount = document.getElementById('medicine-count');
        const acupointCount = document.getElementById('acupoint-count');
        const articleCount = document.getElementById('article-count');

        if (medicineCount) medicineCount.textContent = '10';
        if (acupointCount) acupointCount.textContent = '10';
        if (articleCount) articleCount.textContent = '8';
    }
}

// 加载热门文章
async function loadPopularArticles() {
    try {
        const response = await fetch('/api/home/stats');
        const data = await response.json();

        if (response.ok && data.popular_articles) {
            const container = document.getElementById('popular-articles');
            if (!container) return;

            container.innerHTML = '';

            data.popular_articles.forEach(article => {
                const articleCard = document.createElement('div');
                articleCard.className = 'article-card';
                articleCard.innerHTML = `
                    <div class="article-content">
                        <h3>${article.title}</h3>
                        <div class="article-meta">
                            <span>${article.category === 'expert' ? '专家文章' :
                        article.category === 'seasonal' ? '四季养生' : '中医知识'}</span>
                            <span>${article.view_count || 0} 浏览</span>
                        </div>
                        <p class="article-excerpt">点击查看详情...</p>
                        <a href="#" class="read-more" data-article-id="${article.id}">阅读全文</a>
                    </div>
                `;

                // 添加点击事件
                articleCard.querySelector('.read-more').addEventListener('click', function (e) {
                    e.preventDefault();
                    loadArticleDetail(article.id);
                });

                container.appendChild(articleCard);
            });
        }
    } catch (error) {
        console.error('加载热门文章错误:', error);
    }
}

// 加载文章详情
async function loadArticleDetail(articleId) {
    try {
        const response = await fetch(`/api/articles/${articleId}`);
        const data = await response.json();

        if (response.ok) {
            const content = `
                <h2>${data.title}</h2>
                <div class="article-meta">
                    <span>作者: ${data.author || '未知'}</span>
                    <span>分类: ${data.category === 'expert' ? '专家文章' :
                    data.category === 'seasonal' ? '四季养生' : '中医知识'}</span>
                    <span>发布时间: ${formatDate(data.created_at)}</span>
                    <span>浏览: ${data.view_count}</span>
                </div>
                <div class="article-content" style="margin-top: 20px; line-height: 1.8;">
                    ${data.content.replace(/\n/g, '<br>')}
                </div>
                ${currentUser ? `<button class="btn-primary" style="margin-top: 20px;" onclick="addFavorite('article', ${data.id})">
                    <i class="fas fa-star"></i> 收藏文章
                </button>` : ''}
            `;

            showDetailModal(content);
        }
    } catch (error) {
        console.error('加载文章详情错误:', error);
        showNotification('加载文章详情失败', 'error');
    }
}

// 日期格式化函数
function formatDate(dateString) {
    try {
        const date = new Date(dateString);
        const now = new Date();
        const diff = Math.floor((now - date) / (1000 * 60 * 60 * 24));

        if (diff === 0) {
            return '今天';
        } else if (diff === 1) {
            return '昨天';
        } else if (diff < 7) {
            return `${diff}天前`;
        } else {
            return date.toLocaleDateString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit'
            });
        }
    } catch (e) {
        return dateString;
    }
}

// 加载中药列表
async function loadMedicines(page = 1) {
    const search = document.getElementById('medicine-search')?.value || '';
    const category = document.getElementById('medicine-category')?.value || '';

    try {
        const params = new URLSearchParams({
            page: page,
            per_page: 12,
            ...(search && { search: search }),
            ...(category && { category: category })
        });

        const response = await fetch(`/api/medicines?${params}`);
        const data = await response.json();

        const container = document.getElementById('medicines-list');
        if (!container) return;

        container.innerHTML = '';

        if (response.ok && data.medicines && data.medicines.length > 0) {
            data.medicines.forEach(medicine => {
                const card = document.createElement('div');
                card.className = 'content-card';
                card.innerHTML = `
                    <div class="content-image">
                        ${medicine.image_url ?
                        `<img src="${medicine.image_url}" alt="${medicine.name}" style="width:100%;height:100%;object-fit:cover;">` :
                        `<i class="fas fa-prescription-bottle-alt"></i>`
                    }
                    </div>
                    <div class="content-info">
                        <h3>${medicine.name}</h3>
                        <p>${medicine.pinyin || ''}</p>
                        <p>${medicine.efficacy}</p>
                        <div class="content-meta">
                            <span>${medicine.category || ''}</span>
                            <a href="#" class="read-more" data-medicine-id="${medicine.id}">查看详情</a>
                        </div>
                    </div>
                `;

                // 添加点击事件
                card.querySelector('.read-more').addEventListener('click', function (e) {
                    e.preventDefault();
                    loadMedicineDetail(medicine.id);
                });

                container.appendChild(card);
            });

            // 更新分页控件
            updatePagination('medicine-pagination', data.page, data.pages, loadMedicines);
        } else {
            container.innerHTML = `
                <div class="empty-state" style="grid-column: 1 / -1;">
                    <i class="fas fa-search"></i>
                    <h3>未找到相关中药</h3>
                    <p>请尝试其他搜索关键词</p>
                </div>
            `;
        }
    } catch (error) {
        console.error('加载中药列表错误:', error);
        const container = document.getElementById('medicines-list');
        if (container) {
            container.innerHTML = `
                <div class="empty-state" style="grid-column: 1 / -1;">
                    <i class="fas fa-exclamation-triangle"></i>
                    <h3>加载失败</h3>
                    <p>无法加载中药列表，请稍后重试</p>
                </div>
            `;
        }
    }
}

// 加载中药详情
async function loadMedicineDetail(medicineId) {
    try {
        const response = await fetch(`/api/medicines/${medicineId}`);
        const data = await response.json();

        if (response.ok) {
            const content = `
                <h2>${data.name}</h2>
                <div style="text-align: center; margin: 20px 0;">
                    ${data.image_url ? `<img src="${data.image_url}" alt="${data.name}" style="max-width: 300px; max-height: 200px;">` : ''}
                </div>
                <div class="medicine-meta">
                    <p><strong>拼音:</strong> ${data.pinyin || ''}</p>
                    <p><strong>别名:</strong> ${data.alias || ''}</p>
                    <p><strong>分类:</strong> ${data.category || ''}</p>
                    <p><strong>性味:</strong> ${data.taste || ''}</p>
                    <p><strong>归经:</strong> ${data.meridian_tropism || ''}</p>
                </div>
                <div class="medicine-content" style="margin-top: 20px;">
                    <h3>功效主治</h3>
                    <p>${data.efficacy.replace(/\n/g, '<br>')}</p>
                    
                    ${data.usage_dosage ? `<h3>用法用量</h3><p>${data.usage_dosage.replace(/\n/g, '<br>')}</p>` : ''}
                    
                    ${data.contraindications ? `<h3>禁忌</h3><p>${data.contraindications.replace(/\n/g, '<br>')}</p>` : ''}
                    
                    ${data.modern_research ? `<h3>现代研究</h3><p>${data.modern_research.replace(/\n/g, '<br>')}</p>` : ''}
                </div>
                ${currentUser ? `<button class="btn-primary" style="margin-top: 20px;" onclick="addFavorite('medicine', ${data.id})">
                    <i class="fas fa-star"></i> 收藏此药
                </button>` : ''}
            `;

            showDetailModal(content);
        }
    } catch (error) {
        console.error('加载中药详情错误:', error);
        showNotification('加载中药详情失败', 'error');
    }
}

// 加载穴位列表
async function loadAcupoints(page = 1) {
    const search = document.getElementById('acupoint-search')?.value || '';

    try {
        const params = new URLSearchParams({
            page: page,
            per_page: 12,
            ...(search && { search: search })
        });

        const response = await fetch(`/api/acupoints?${params}`);
        const data = await response.json();

        const container = document.getElementById('acupoints-list');
        if (!container) return;

        container.innerHTML = '';

        if (response.ok && data.acupoints && data.acupoints.length > 0) {
            data.acupoints.forEach(acupoint => {
                const card = document.createElement('div');
                card.className = 'content-card';
                card.innerHTML = `
                    <div class="content-image">
                        ${acupoint.image_url ?
                        `<img src="${acupoint.image_url}" alt="${acupoint.name}" style="width:100%;height:100%;object-fit:cover;">` :
                        `<i class="fas fa-dot-circle"></i>`
                    }
                    </div>
                    <div class="content-info">
                        <h3>${acupoint.name}</h3>
                        <p>${acupoint.pinyin || ''} (${acupoint.code || ''})</p>
                        <p>${acupoint.location}</p>
                        <p>${acupoint.indications}</p>
                        <div class="content-meta">
                            <a href="#" class="read-more" data-acupoint-id="${acupoint.id}">查看详情</a>
                        </div>
                    </div>
                `;

                // 添加点击事件
                card.querySelector('.read-more').addEventListener('click', function (e) {
                    e.preventDefault();
                    loadAcupointDetail(acupoint.id);
                });

                container.appendChild(card);
            });

            // 更新分页控件
            updatePagination('acupoint-pagination', data.page, data.pages, loadAcupoints);
        } else {
            container.innerHTML = `
                <div class="empty-state" style="grid-column: 1 / -1;">
                    <i class="fas fa-search"></i>
                    <h3>未找到相关穴位</h3>
                    <p>请尝试其他搜索关键词</p>
                </div>
            `;
        }
    } catch (error) {
        console.error('加载穴位列表错误:', error);
        const container = document.getElementById('acupoints-list');
        if (container) {
            container.innerHTML = `
                <div class="empty-state" style="grid-column: 1 / -1;">
                    <i class="fas fa-exclamation-triangle"></i>
                    <h3>加载失败</h3>
                    <p>无法加载穴位列表，请稍后重试</p>
                </div>
            `;
        }
    }
}

// 加载穴位详情
async function loadAcupointDetail(acupointId) {
    try {
        const response = await fetch(`/api/acupoints/${acupointId}`);
        const data = await response.json();

        if (response.ok) {
            const content = `
                <h2>${data.name}</h2>
                <div style="text-align: center; margin: 20px 0;">
                    ${data.image_url ? `<img src="${data.image_url}" alt="${data.name}" style="max-width: 300px; max-height: 200px;">` : ''}
                </div>
                <div class="acupoint-meta">
                    <p><strong>拼音:</strong> ${data.pinyin || ''}</p>
                    <p><strong>代码:</strong> ${data.code || ''}</p>
                </div>
                <div class="acupoint-content" style="margin-top: 20px;">
                    <h3>定位</h3>
                    <p>${data.location.replace(/\n/g, '<br>')}</p>
                    
                    <h3>主治</h3>
                    <p>${data.indications.replace(/\n/g, '<br>')}</p>
                    
                    ${data.manipulation ? `<h3>操作方法</h3><p>${data.manipulation.replace(/\n/g, '<br>')}</p>` : ''}
                    
                    ${data.precautions ? `<h3>注意事项</h3><p>${data.precautions.replace(/\n/g, '<br>')}</p>` : ''}
                </div>
                ${currentUser ? `<button class="btn-primary" style="margin-top: 20px;" onclick="addFavorite('acupoint', ${data.id})">
                    <i class="fas fa-star"></i> 收藏此穴位
                </button>` : ''}
            `;

            showDetailModal(content);
        }
    } catch (error) {
        console.error('加载穴位详情错误:', error);
        showNotification('加载穴位详情失败', 'error');
    }
}

// 加载文章列表
async function loadArticles(page = 1, category = null) {
    if (!category) {
        const activeTab = document.querySelector('.tab-btn.active');
        if (activeTab) {
            category = activeTab.getAttribute('data-category');
        }
    }

    const search = document.getElementById('article-search')?.value || '';
    const season = document.getElementById('article-season')?.value || '';
    const sort = document.getElementById('article-sort')?.value || 'newest';

    // 显示加载状态
    const container = document.getElementById('articles-list');
    if (!container) return;

    container.innerHTML = `
        <div class="loading-spinner" style="grid-column: 1 / -1;">
            <i class="fas fa-spinner fa-spin"></i>
            <p>加载文章中...</p>
        </div>
    `;

    try {
        const params = new URLSearchParams({
            page: page,
            per_page: 9,
            ...(category && { category: category }),
            ...(search && { search: search }),
            ...(season && { season: season }),
            ...(sort && { sort_by: sort })
        });

        const response = await fetch(`/api/articles?${params}`);
        const data = await response.json();

        container.innerHTML = '';

        if (response.ok && data.articles && data.articles.length > 0) {
            data.articles.forEach((article, index) => {
                const articleDiv = document.createElement('div');
                articleDiv.className = 'article-card';
                articleDiv.setAttribute('data-category', article.category);

                let icon = 'fas fa-file-alt';
                let seasonClass = '';
                let seasonText = '';

                if (article.category === 'expert') {
                    icon = 'fas fa-user-md';
                } else if (article.category === 'seasonal') {
                    icon = 'fas fa-leaf';
                    seasonClass = `season-${article.season || 'general'}`;
                    seasonText = article.season === 'spring' ? '春季' :
                        article.season === 'summer' ? '夏季' :
                            article.season === 'autumn' ? '秋季' :
                                article.season === 'winter' ? '冬季' : '四季';
                } else {
                    icon = 'fas fa-book';
                }

                articleDiv.innerHTML = `
                    <div class="article-image ${seasonClass}">
                        <i class="${icon}"></i>
                        ${article.season ? `<div class="season-tag ${article.season}">${seasonText}</div>` : ''}
                        <div class="article-category">
                            ${article.category === 'expert' ? '专家文章' :
                        article.category === 'seasonal' ? '四季养生' : '中医知识'}
                        </div>
                    </div>
                    <div class="article-content">
                        <h3>${article.title}</h3>
                        <div class="article-meta">
                            <div class="author-info">
                                <i class="fas fa-user"></i>
                                <span>${article.author || '中医科普'}</span>
                            </div>
                            <div class="view-count">
                                <i class="fas fa-eye"></i>
                                <span>${article.view_count}</span>
                            </div>
                        </div>
                        <p class="article-excerpt">${article.content}</p>
                        <div class="article-footer">
                            <a href="#" class="read-more" data-article-id="${article.id}">
                                阅读全文
                                <i class="fas fa-arrow-right"></i>
                            </a>
                            <div class="article-date">
                                ${formatDate(article.created_at)}
                            </div>
                        </div>
                    </div>
                `;

                // 添加点击事件
                articleDiv.querySelector('.read-more').addEventListener('click', function (e) {
                    e.preventDefault();
                    loadArticleDetail(article.id);
                });

                container.appendChild(articleDiv);
            });

            // 更新分页控件
            updatePagination('article-pagination', data.page, data.pages, (page) => loadArticles(page, category));
        } else {
            container.innerHTML = `
                <div class="empty-state" style="grid-column: 1 / -1;">
                    <i class="fas fa-file-alt"></i>
                    <h3>暂无文章</h3>
                    <p>${search ? '没有找到相关文章，请尝试其他关键词' : '暂无相关内容，请稍后再来'}</p>
                </div>
            `;
        }
    } catch (error) {
        console.error('加载文章列表错误:', error);
        container.innerHTML = `
            <div class="empty-state" style="grid-column: 1 / -1;">
                <i class="fas fa-exclamation-triangle"></i>
                <h3>加载失败</h3>
                <p>无法加载文章，请检查网络连接后重试</p>
            </div>
        `;
    }
}

// 更新分页控件
function updatePagination(containerId, currentPage, totalPages, callback) {
    const container = document.getElementById(containerId);
    if (!container || totalPages <= 1) return;

    container.innerHTML = '';

    // 上一页按钮
    if (currentPage > 1) {
        const prevBtn = document.createElement('button');
        prevBtn.className = 'page-btn';
        prevBtn.textContent = '上一页';
        prevBtn.addEventListener('click', () => callback(currentPage - 1));
        container.appendChild(prevBtn);
    }

    // 页码按钮
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, startPage + 4);

    for (let i = startPage; i <= endPage; i++) {
        const pageBtn = document.createElement('button');
        pageBtn.className = `page-btn ${i === currentPage ? 'active' : ''}`;
        pageBtn.textContent = i;
        pageBtn.addEventListener('click', () => callback(i));
        container.appendChild(pageBtn);
    }

    // 下一页按钮
    if (currentPage < totalPages) {
        const nextBtn = document.createElement('button');
        nextBtn.className = 'page-btn';
        nextBtn.textContent = '下一页';
        nextBtn.addEventListener('click', () => callback(currentPage + 1));
        container.appendChild(nextBtn);
    }
}

// 加载体质测试
async function loadConstitutionTest() {
    if (!currentUser && !userGender) {
        showAuthModal();
        return;
    }

    // 确保有性别信息
    const testGender = userGender || (currentUser && currentUser.gender);

    if (!testGender) {
        showNotification('请先设置性别', 'warning');
        return;
    }

    try {
        // 传递性别参数获取对应问题
        const response = await fetch(`/api/constitution/questions?gender=${testGender}`);
        const data = await response.json();

        if (response.ok && data.questions && data.questions.length > 0) {
            questions = data.questions;
            currentQuestionIndex = 0;
            testAnswers = {};
            testStarted = true;

            displayQuestion(currentQuestionIndex);
            updateProgress();

            console.log(`已加载 ${questions.length} 个测试问题（性别: ${testGender}）`);
        } else {
            showNotification('加载测试问题失败，请稍后重试', 'error');
        }
    } catch (error) {
        console.error('加载体质测试错误:', error);
        showNotification('加载测试问题失败', 'error');
    }
}

// 显示测试问题
function displayQuestion(index) {
    if (index >= questions.length) {
        // 所有问题已回答，显示提交按钮
        const submitTestBtn = document.getElementById('submit-test');
        const nextQuestionBtn = document.getElementById('next-question');
        if (submitTestBtn) submitTestBtn.style.display = 'flex';
        if (nextQuestionBtn) nextQuestionBtn.style.display = 'none';
        return;
    }

    const question = questions[index];
    const container = document.getElementById('test-questions');
    if (!container) return;

    // 为选项添加字母标识
    const optionLetters = ['A', 'B', 'C', 'D', 'E'];

    container.innerHTML = `
        <div class="question-card">
            <div class="question-text">${index + 1}. ${question.question}</div>
            ${question.gender && question.gender !== 'common' ?
            `<div class="question-note" style="color: var(--primary-color); font-size: 0.9rem; margin-bottom: 15px;">
                    <i class="fas fa-${question.gender === 'male' ? 'male' : 'female'}"></i>
                    此题主要针对${question.gender === 'male' ? '男性' : '女性'}，请根据实际情况选择
                </div>` : ''}
            <div class="options-list" id="options-container">
                ${question.options.map((option, i) => `
                    <div class="option-item ${testAnswers[question.id] === option.id ? 'selected' : ''}" 
                         data-question-id="${question.id}" 
                         data-option-id="${option.id}"
                         data-option-index="${i}">
                        <span class="option-text">${optionLetters[i]}. ${option.option_text}</span>
                        <span class="option-score">${option.score}分</span>
                    </div>
                `).join('')}
            </div>
        </div>
    `;

    // 更新计数器
    const questionCounter = document.getElementById('question-counter');
    if (questionCounter) {
        questionCounter.textContent = `问题 ${index + 1} / ${questions.length}`;
    }

    // 更新按钮状态
    const prevBtn = document.getElementById('prev-question');
    const nextBtn = document.getElementById('next-question');
    const submitBtn = document.getElementById('submit-test');

    if (prevBtn) prevBtn.disabled = index === 0;
    if (nextBtn) nextBtn.style.display = index === questions.length - 1 ? 'none' : 'flex';
    if (submitBtn) submitBtn.style.display = index === questions.length - 1 ? 'flex' : 'none';

    // 更新进度条
    updateProgress();

    // 添加选项点击事件
    document.querySelectorAll('.option-item').forEach(item => {
        item.addEventListener('click', function () {
            const questionId = parseInt(this.getAttribute('data-question-id'));
            const optionId = parseInt(this.getAttribute('data-option-id'));

            // 保存答案
            testAnswers[questionId] = optionId;

            // 更新选项样式
            document.querySelectorAll('.option-item').forEach(opt => {
                opt.classList.remove('selected');
            });
            this.classList.add('selected');

            // 如果当前是最后一题，自动显示提交按钮
            if (currentQuestionIndex === questions.length - 1) {
                const submitBtn = document.getElementById('submit-test');
                const nextBtn = document.getElementById('next-question');
                if (submitBtn) submitBtn.style.display = 'flex';
                if (nextBtn) nextBtn.style.display = 'none';
            }
        });
    });

    // 上一题按钮事件
    const prevQuestionBtn = document.getElementById('prev-question');
    if (prevQuestionBtn) {
        prevQuestionBtn.onclick = function () {
            if (currentQuestionIndex > 0) {
                currentQuestionIndex--;
                displayQuestion(currentQuestionIndex);
            }
        };
    }

    // 下一题按钮事件
    const nextQuestionBtn = document.getElementById('next-question');
    if (nextQuestionBtn) {
        nextQuestionBtn.onclick = function () {
            if (currentQuestionIndex < questions.length - 1) {
                // 检查当前问题是否已回答
                const currentQuestion = questions[currentQuestionIndex];
                if (!testAnswers[currentQuestion.id]) {
                    showNotification('请选择答案后再进入下一题', 'warning');
                    return;
                }

                currentQuestionIndex++;
                displayQuestion(currentQuestionIndex);
            }
        };
    }
}

// 更新进度条
function updateProgress() {
    const progressContainer = document.querySelector('.progress-container');
    const testContainer = document.getElementById('test-container');

    if (!progressContainer && testContainer && questions.length > 0) {
        const progressHTML = `
            <div class="progress-container">
                <div class="progress-bar">
                    <div class="progress-fill" id="progress-fill" style="width: ${((currentQuestionIndex + 1) / questions.length) * 100}%"></div>
                </div>
                <div class="progress-text">
                    <span>已完成 ${currentQuestionIndex + 1} / ${questions.length}</span>
                    <span>${Math.round(((currentQuestionIndex + 1) / questions.length) * 100)}%</span>
                </div>
            </div>
        `;

        const testQuestions = document.getElementById('test-questions');
        if (testQuestions) {
            testQuestions.insertAdjacentHTML('beforebegin', progressHTML);
        }
    } else if (progressContainer && questions.length > 0) {
        // 更新现有的进度条
        const progressFill = document.getElementById('progress-fill');
        const progressText = progressContainer.querySelector('.progress-text');

        if (progressFill) {
            progressFill.style.width = `${((currentQuestionIndex + 1) / questions.length) * 100}%`;
        }

        if (progressText) {
            progressText.innerHTML = `
                <span>已完成 ${currentQuestionIndex + 1} / ${questions.length}</span>
                <span>${Math.round(((currentQuestionIndex + 1) / questions.length) * 100)}%</span>
            `;
        }
    }
}

// 提交体质测试
async function submitConstitutionTest() {
    if (!userGender) {
        showNotification('请先选择性别', 'warning');
        return;
    }

    // 检查是否所有问题都已回答
    const unanswered = questions.filter(q => !testAnswers[q.id]);
    if (unanswered.length > 0) {
        showNotification(`还有${unanswered.length}个问题未回答，请完成所有问题后再提交。`, 'warning');

        // 跳转到第一个未回答的问题
        const firstUnanswered = unanswered[0];
        const unansweredIndex = questions.findIndex(q => q.id === firstUnanswered.id);
        if (unansweredIndex !== -1) {
            currentQuestionIndex = unansweredIndex;
            displayQuestion(currentQuestionIndex);
        }

        return;
    }

    // 准备答案数据
    const answers = Object.keys(testAnswers).map(questionId => ({
        question_id: parseInt(questionId),
        option_id: testAnswers[questionId]
    }));

    try {
        showNotification('正在提交测试结果...', 'info');

        const response = await fetch('/api/constitution/submit', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                answers,
                gender: userGender
            })
        });

        const data = await response.json();

        if (response.ok) {
            // 显示结果
            displayTestResult(data.result);

            // 更新用户体质类型显示
            if (currentUser) {
                currentUser.constitution_type = data.result.constitution_type;
                const sidebarConstitution = document.getElementById('sidebar-constitution');
                const profileConstitution = document.getElementById('profile-constitution');

                if (sidebarConstitution) {
                    sidebarConstitution.textContent = `体质: ${data.result.constitution_type}`;
                }
                if (profileConstitution) {
                    profileConstitution.value = data.result.constitution_type;
                }
            }
        } else {
            showNotification(`提交失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('提交体质测试错误:', error);
        showNotification('提交过程中发生错误，请稍后再试。', 'error');
    }
}

// 显示测试结果
function displayTestResult(result) {
    const container = document.getElementById('test-result');
    const content = document.getElementById('result-content');

    if (!container || !content) return;

    // 隐藏测试容器，显示结果
    const testContainer = document.getElementById('test-container');
    if (testContainer) testContainer.style.display = 'none';
    container.style.display = 'block';

    // 英文维度到中文的映射
    const dimensionCnMap = {
        'yangxu': '阳虚',
        'yinxu': '阴虚',
        'qixu': '气虚',
        'tanshi': '痰湿',
        'shire': '湿热',
        'xueyu': '血瘀',
        'tebing': '特禀',
        'qiyu': '气郁',
        'pinghe': '平和'
    };

    // 生成分数图表
    let scoresHTML = '<div class="scores-chart">';
    for (const [dimension, score] of Object.entries(result.scores || {})) {
        const dimensionName = dimensionCnMap[dimension] || dimension;
        scoresHTML += `
            <div class="score-item">
                <div class="score-label">${dimensionName}</div>
                <div class="score-value">${Math.round(score)}</div>
            </div>
        `;
    }
    scoresHTML += '</div>';

    content.innerHTML = `
        <div class="result-summary">
            <div class="constitution-type">
                <h4>您的体质类型: ${result.constitution_type || '未知'}</h4>
                <p>测试时间: ${result.test_date || formatDate(new Date())}</p>
            </div>
            
            <h4>各体质维度分数:</h4>
            ${scoresHTML}
            
            <div class="constitution-advice">
                <h4>养生建议:</h4>
                <p>${result.advice || '请根据体质类型进行针对性调理。'}</p>
            </div>
        </div>
        <div style="text-align: center; margin-top: 30px;">
            <button class="btn-primary" onclick="resetTestState(); showSection('test');" style="margin-right: 10px;">
                <i class="fas fa-redo"></i> 重新测试
            </button>
            <button class="btn-primary" onclick="showSection('checkin')">
                <i class="fas fa-calendar-check"></i> 开始养生打卡
            </button>
        </div>
    `;

    // 滚动到结果区域
    container.scrollIntoView({ behavior: 'smooth' });
}

// 加载测试历史
async function loadTestHistory() {
    try {
        const response = await fetch('/api/constitution/history', {
            headers: {
                'Authorization': `Bearer ${currentToken}`
            }
        });

        const data = await response.json();

        if (response.ok) {
            const container = document.getElementById('test-history');
            if (!container) return;

            container.innerHTML = '';

            if (!data.history || data.history.length === 0) {
                container.innerHTML = `
                    <div class="empty-state">
                        <i class="fas fa-history"></i>
                        <h3>暂无测试历史</h3>
                        <p>您还没有进行过体质测试，快去测试一下吧！</p>
                    </div>
                `;
                return;
            }

            if (data.history) {
                data.history.forEach(result => {
                    const resultDiv = document.createElement('div');
                    resultDiv.className = 'history-card';
                    resultDiv.innerHTML = `
                        <div class="history-header">
                            <div class="history-date">测试时间: ${formatDate(result.test_date)}</div>
                            <div class="history-type">${result.constitution_type}</div>
                        </div>
                        <p class="history-advice">${result.advice}</p>
                        <div class="history-actions">
                            <button class="btn-primary" onclick="viewTestResult(${result.id})">
                                <i class="fas fa-eye"></i> 查看详情
                            </button>
                        </div>
                    `;

                    container.appendChild(resultDiv);
                });
            }
        }
    } catch (error) {
        console.error('加载测试历史错误:', error);
        showNotification('加载测试历史失败', 'error');
    }
}

// 查看测试结果详情
async function viewTestResult(resultId) {
    try {
        const response = await fetch(`/api/constitution/history/${resultId}`, {
            headers: {
                'Authorization': `Bearer ${currentToken}`
            }
        });

        const data = await response.json();

        if (response.ok) {
            // 构建详细的测试结果内容
            let scoresHTML = '<div class="scores-chart" style="margin: 20px 0;">';
            if (data.scores) {
                for (const [dimension, score] of Object.entries(data.scores)) {
                    const dimensionName = {
                        'yangxu': '阳虚',
                        'yinxu': '阴虚',
                        'qixu': '气虚',
                        'tanshi': '痰湿',
                        'shire': '湿热',
                        'xueyu': '血瘀',
                        'tebing': '特禀',
                        'qiyu': '气郁',
                        'pinghe': '平和'
                    }[dimension] || dimension;

                    scoresHTML += `
                        <div class="score-item">
                            <div class="score-label">${dimensionName}</div>
                            <div class="score-value">${score}</div>
                        </div>
                    `;
                }
            }
            scoresHTML += '</div>';

            const content = `
                <h2>历史测试结果详情</h2>
                <div class="result-meta" style="margin-bottom: 20px;">
                    <p><strong>测试时间:</strong> ${formatDate(data.test_date)}</p>
                    <p><strong>体质类型:</strong> ${data.constitution_type}</p>
                </div>
                
                <h3>各维度分数详情</h3>
                ${scoresHTML}
                
                <h3>养生建议</h3>
                <div class="constitution-advice" style="padding: 15px; background-color: #f9f9f9; border-radius: 8px; margin: 15px 0;">
                    <p>${data.advice || '无建议'}</p>
                </div>
                
                <div style="text-align: center; margin-top: 20px;">
                    <button class="btn-primary" onclick="showSection('test')">
                        <i class="fas fa-redo"></i> 重新测试
                    </button>
                </div>
            `;

            showDetailModal(content);
        } else {
            showNotification(`获取详情失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('查看测试结果详情错误:', error);
        showNotification('获取详情过程中发生错误，请稍后再试。', 'error');
    }
}

// 提交打卡
async function submitCheckin() {
    const date = document.getElementById('checkin-date')?.value;
    const sleepQuality = document.getElementById('sleep-quality')?.value;
    const mood = document.getElementById('mood')?.value;
    const energyLevel = document.getElementById('energy-level')?.value;
    const exerciseMinutes = document.getElementById('exercise-minutes')?.value;
    const waterIntake = document.getElementById('water-intake')?.value;
    const tcmPractice = document.getElementById('tcm-practice')?.value;
    const notes = document.getElementById('notes')?.value;

    if (!date) {
        showNotification('请选择日期', 'warning');
        return;
    }

    try {
        const response = await fetch('/api/checkin', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                checkin_date: date,
                sleep_quality: sleepQuality || null,
                mood: mood || null,
                energy_level: energyLevel || null,
                exercise_minutes: exerciseMinutes ? parseInt(exerciseMinutes) : null,
                water_intake_ml: waterIntake ? parseInt(waterIntake) : null,
                tcm_practice: tcmPractice || null,
                notes: notes || null
            })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('打卡成功！', 'success');
            resetCheckinForm();
            loadCheckinStats();
            loadRecentCheckins();
        } else {
            showNotification(`打卡失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('提交打卡错误:', error);
        showNotification('打卡过程中发生错误，请稍后再试。', 'error');
    }
}

// 更新打卡记录
async function updateCheckin(checkinId) {
    const date = document.getElementById('checkin-date')?.value;
    const sleepQuality = document.getElementById('sleep-quality')?.value;
    const mood = document.getElementById('mood')?.value;
    const energyLevel = document.getElementById('energy-level')?.value;
    const exerciseMinutes = document.getElementById('exercise-minutes')?.value;
    const waterIntake = document.getElementById('water-intake')?.value;
    const tcmPractice = document.getElementById('tcm-practice')?.value;
    const notes = document.getElementById('notes')?.value;

    if (!date) {
        showNotification('请选择日期', 'warning');
        return;
    }

    try {
        const response = await fetch(`/api/checkin/${checkinId}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                checkin_date: date,
                sleep_quality: sleepQuality || null,
                mood: mood || null,
                energy_level: energyLevel || null,
                exercise_minutes: exerciseMinutes ? parseInt(exerciseMinutes) : null,
                water_intake_ml: waterIntake ? parseInt(waterIntake) : null,
                tcm_practice: tcmPractice || null,
                notes: notes || null
            })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('打卡记录更新成功！', 'success');
            resetCheckinForm();
            loadCheckinStats();
            loadRecentCheckins();
        } else {
            showNotification(`更新失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('更新打卡错误:', error);
        showNotification('更新过程中发生错误，请稍后再试。', 'error');
    }
}

// 编辑打卡记录
function editCheckin(checkin) {
    // 填充表单
    document.getElementById('checkin-date').value = checkin.checkin_date;
    document.getElementById('sleep-quality').value = checkin.sleep_quality || '';
    document.getElementById('mood').value = checkin.mood || '';
    document.getElementById('energy-level').value = checkin.energy_level || '';
    document.getElementById('exercise-minutes').value = checkin.exercise_minutes || '';
    document.getElementById('water-intake').value = checkin.water_intake_ml || '';
    document.getElementById('tcm-practice').value = checkin.tcm_practice || '';
    document.getElementById('notes').value = checkin.notes || '';

    // 设置编辑状态
    editingCheckinId = checkin.id;

    // 更改提交按钮文本
    const submitBtn = document.querySelector('#checkin-form button[type="submit"]');
    if (submitBtn) {
        submitBtn.textContent = '更新打卡';
        submitBtn.innerHTML = '<i class="fas fa-save"></i> 更新打卡';
    }

    // 滚动到表单
    const checkinForm = document.querySelector('.checkin-form');
    if (checkinForm) {
        checkinForm.scrollIntoView({ behavior: 'smooth' });
    }

    showNotification('正在编辑打卡记录，修改后点击"更新打卡"按钮保存。', 'info');
}

// 取消编辑打卡记录
function cancelEditCheckin() {
    resetCheckinForm();
    showNotification('已取消编辑', 'info');
}

// 重置打卡表单
function resetCheckinForm() {
    const today = new Date().toISOString().split('T')[0];
    const checkinForm = document.getElementById('checkin-form');
    if (checkinForm) checkinForm.reset();

    const checkinDate = document.getElementById('checkin-date');
    if (checkinDate) checkinDate.value = today;

    // 重置编辑状态
    editingCheckinId = null;

    // 恢复提交按钮文本
    const submitBtn = document.querySelector('#checkin-form button[type="submit"]');
    if (submitBtn) {
        submitBtn.textContent = '提交打卡';
        submitBtn.innerHTML = '<i class="fas fa-calendar-check"></i> 提交打卡';
    }
}

// 加载打卡统计
async function loadCheckinStats() {
    try {
        const response = await fetch('/api/checkin/stats', {
            headers: {
                'Authorization': `Bearer ${currentToken}`
            }
        });

        const data = await response.json();

        if (response.ok) {
            const container = document.getElementById('checkin-stats');
            if (!container) return;

            container.innerHTML = `
                <div class="stats-grid">
                    <div class="stat-card">
                        <span class="stat-value">${data.total_checkins || 0}</span>
                        <span class="stat-label">累计打卡</span>
                    </div>
                    <div class="stat-card">
                        <span class="stat-value">${data.avg_sleep_quality || '无'}</span>
                        <span class="stat-label">平均睡眠</span>
                    </div>
                    <div class="stat-card">
                        <span class="stat-value">${data.avg_mood || '无'}</span>
                        <span class="stat-label">平均心情</span>
                    </div>
                    <div class="stat-card">
                        <span class="stat-value">${data.avg_exercise_minutes || 0}</span>
                        <span class="stat-label">平均运动(分钟)</span>
                    </div>
                    <div class="stat-card">
                        <span class="stat-value">${data.avg_water_intake_ml || 0}</span>
                        <span class="stat-label">平均饮水(ml)</span>
                    </div>
                    <div class="stat-card">
                        <span class="stat-value">${data.common_practice || '无'}</span>
                        <span class="stat-label">常用养生法</span>
                    </div>
                </div>
            `;
        }
    } catch (error) {
        console.error('加载打卡统计错误:', error);
        const container = document.getElementById('checkin-stats');
        if (container) {
            container.innerHTML = '<p>加载打卡统计失败，请稍后重试。</p>';
        }
    }
}

// 加载近期打卡记录 - 修正：添加更详细的错误处理和调试信息
async function loadRecentCheckins() {
    try {
        console.log('正在加载打卡记录...');
        console.log('当前用户:', currentUser);
        console.log('当前token:', currentToken ? '有token' : '无token');

        const response = await fetch('/api/checkin', {
            headers: {
                'Authorization': `Bearer ${currentToken}`
            }
        });

        console.log('API响应状态:', response.status);

        const data = await response.json();
        console.log('API返回数据:', data);

        if (response.ok) {
            const container = document.getElementById('recent-checkins');
            if (!container) {
                console.error('未找到打卡记录容器');
                return;
            }

            container.innerHTML = '';

            // 修正：确保我们访问正确的数据结构
            const checkins = data.checkins || [];
            console.log('打卡记录数量:', checkins.length);

            if (checkins.length === 0) {
                container.innerHTML = `
                    <div style="text-align: center; padding: 30px; color: var(--text-light);">
                        <i class="fas fa-calendar-plus" style="font-size: 3rem; margin-bottom: 15px; color: #e0e0e0;"></i>
                        <h3>暂无打卡记录</h3>
                        <p>点击上方表单开始您的养生打卡吧！</p>
                    </div>
                `;
                return;
            }

            // 只显示最近5条记录
            const recentCheckins = checkins.slice(0, 5);
            console.log('显示最近', recentCheckins.length, '条记录');

            recentCheckins.forEach(checkin => {
                const sleepText = {
                    'poor': '较差',
                    'fair': '一般',
                    'good': '良好',
                    'excellent': '很好'
                };

                const moodText = {
                    'poor': '低落',
                    'fair': '一般',
                    'good': '平静',
                    'excellent': '愉快'
                };

                const checkinDiv = document.createElement('div');
                checkinDiv.className = 'article-card';
                checkinDiv.style.marginBottom = '15px';
                checkinDiv.innerHTML = `
                    <div class="article-content">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                            <h4>${checkin.checkin_date || '未知日期'}</h4>
                            <div class="checkin-actions">
                                <button class="btn-primary edit-checkin-btn" data-id="${checkin.id}" style="padding: 5px 10px; font-size: 0.9rem;">
                                    <i class="fas fa-edit"></i> 编辑
                                </button>
                            </div>
                        </div>
                        <div class="article-meta" style="margin-bottom: 10px;">
                            <span>睡眠: ${sleepText[checkin.sleep_quality] || '未记录'}</span>
                            <span>心情: ${moodText[checkin.mood] || '未记录'}</span>
                            ${checkin.tcm_practice ? `<span>养生: ${checkin.tcm_practice}</span>` : ''}
                        </div>
                        ${checkin.notes ? `<p style="color: var(--text-color); margin-bottom: 10px;">${checkin.notes.substring(0, 100)}${checkin.notes.length > 100 ? '...' : ''}</p>` : ''}
                        <div style="font-size: 0.85rem; color: var(--text-light);">
                            ${checkin.exercise_minutes ? `<span>运动: ${checkin.exercise_minutes}分钟</span>` : ''}
                            ${checkin.water_intake_ml ? `<span style="margin-left: 15px;">饮水: ${checkin.water_intake_ml}ml</span>` : ''}
                        </div>
                    </div>
                `;

                // 添加编辑按钮点击事件
                const editBtn = checkinDiv.querySelector('.edit-checkin-btn');
                editBtn.addEventListener('click', function () {
                    editCheckin(checkin);
                });

                container.appendChild(checkinDiv);
            });

            // 添加取消编辑按钮（如果正在编辑）
            if (editingCheckinId) {
                const cancelBtn = document.createElement('button');
                cancelBtn.className = 'btn-primary';
                cancelBtn.style.marginTop = '10px';
                cancelBtn.style.backgroundColor = 'var(--text-light)';
                cancelBtn.innerHTML = '<i class="fas fa-times"></i> 取消编辑';
                cancelBtn.addEventListener('click', cancelEditCheckin);
                container.appendChild(cancelBtn);
            }
        } else {
            console.error('获取打卡记录失败:', data.message);
            const container = document.getElementById('recent-checkins');
            if (container) {
                container.innerHTML = `
                    <div style="text-align: center; padding: 30px; color: #f44336;">
                        <i class="fas fa-exclamation-triangle" style="font-size: 3rem; margin-bottom: 15px;"></i>
                        <h3>加载失败</h3>
                        <p>${data.message || '获取打卡记录失败'}</p>
                        <button class="btn-primary" onclick="loadRecentCheckins()" style="margin-top: 10px;">
                            <i class="fas fa-redo"></i> 重新加载
                        </button>
                    </div>
                `;
            }
        }
    } catch (error) {
        console.error('加载打卡记录错误:', error);
        const container = document.getElementById('recent-checkins');
        if (container) {
            container.innerHTML = `
                <div style="text-align: center; padding: 30px; color: #f44336;">
                    <i class="fas fa-exclamation-triangle" style="font-size: 3rem; margin-bottom: 15px;"></i>
                    <h3>网络错误</h3>
                    <p>无法连接到服务器，请检查网络连接后重试。</p>
                    <button class="btn-primary" onclick="loadRecentCheckins()" style="margin-top: 10px;">
                        <i class="fas fa-redo"></i> 重新加载
                    </button>
                </div>
            `;
        }
    }
}

// 加载用户收藏
async function loadFavorites(type = 'medicine') {
    try {
        const response = await fetch(`/api/favorites?item_type=${type}`, {
            headers: {
                'Authorization': `Bearer ${currentToken}`
            }
        });

        const data = await response.json();

        if (response.ok) {
            const container = document.getElementById('favorites-list');
            if (!container) return;

            container.innerHTML = '';

            if (!data.favorites || data.favorites.length === 0) {
                container.innerHTML = `
                    <div class="favorite-empty">
                        <i class="fas fa-star"></i>
                        <h3>暂无收藏</h3>
                        <p>您还没有收藏任何${type === 'medicine' ? '中药' : type === 'acupoint' ? '穴位' : '文章'}</p>
                    </div>
                `;
                return;
            }

            data.favorites.forEach(fav => {
                const favDiv = document.createElement('div');
                favDiv.className = 'favorite-card';

                let icon = 'fas fa-star';
                let typeText = '收藏';
                let title = '';
                let description = '';

                if (fav.type === 'medicine') {
                    icon = 'fas fa-prescription-bottle-alt';
                    typeText = '中药';
                    title = fav.name;
                    description = fav.efficacy || '暂无描述';
                } else if (fav.type === 'acupoint') {
                    icon = 'fas fa-dot-circle';
                    typeText = '穴位';
                    title = fav.name;
                    description = fav.location || '暂无描述';
                } else if (fav.type === 'article') {
                    icon = 'fas fa-file-alt';
                    typeText = '文章';
                    title = fav.title;
                    description = fav.content || '暂无内容';
                }

                favDiv.innerHTML = `
                    <div class="favorite-header">
                        <div class="favorite-icon">
                            <i class="${icon}"></i>
                        </div>
                        <h4>${title}</h4>
                        <div class="favorite-type">${typeText}</div>
                    </div>
                    <div class="favorite-content">
                        <p>${description.substring(0, 100)}${description.length > 100 ? '...' : ''}</p>
                        <div class="favorite-footer">
                            <div class="favorite-date">收藏时间: ${formatDate(fav.created_at)}</div>
                            <div class="favorite-actions">
                                <button class="btn-primary" onclick="${fav.type === 'medicine' ? `loadMedicineDetail(${fav.id})` :
                        fav.type === 'acupoint' ? `loadAcupointDetail(${fav.id})` : `loadArticleDetail(${fav.id})`}">
                                    <i class="fas fa-eye"></i> 查看
                                </button>
                                <button class="btn-primary" onclick="deleteFavorite(${fav.favorite_id})" style="background: linear-gradient(135deg, #f44336, #d32f2f);">
                                    <i class="fas fa-trash"></i> 删除
                                </button>
                            </div>
                        </div>
                    </div>
                `;

                container.appendChild(favDiv);
            });
        }
    } catch (error) {
        console.error('加载收藏错误:', error);
        showNotification('加载收藏失败', 'error');
    }
}

// 添加收藏
async function addFavorite(itemType, itemId) {
    if (!currentUser) {
        showAuthModal();
        return;
    }

    try {
        const response = await fetch('/api/favorites', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                item_type: itemType,
                item_id: itemId
            })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('收藏成功！', 'success');
        } else {
            showNotification(`收藏失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('添加收藏错误:', error);
        showNotification('收藏过程中发生错误，请稍后再试。', 'error');
    }
}

// 删除收藏
async function deleteFavorite(favoriteId) {
    if (!confirm('确定要取消收藏吗？')) {
        return;
    }

    try {
        const response = await fetch(`/api/favorites/${favoriteId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${currentToken}`
            }
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('已取消收藏', 'success');
            // 重新加载收藏列表
            const activeTab = document.querySelector('.fav-tab.active');
            if (activeTab) {
                const type = activeTab.getAttribute('data-type');
                loadFavorites(type);
            }
        } else {
            showNotification(`取消收藏失败: ${data.message}`, 'error');
        }
    } catch (error) {
        console.error('删除收藏错误:', error);
        showNotification('取消收藏过程中发生错误，请稍后再试。', 'error');
    }
}

// 加载用户个人资料
function loadUserProfile() {
    if (currentUser) {
        const profileUsername = document.getElementById('profile-username');
        const profileEmail = document.getElementById('profile-email');
        const profilePhone = document.getElementById('profile-phone');
        const profileGender = document.getElementById('profile-gender');
        const profileConstitution = document.getElementById('profile-constitution');

        if (profileUsername) profileUsername.value = currentUser.username;
        if (profileEmail) profileEmail.value = currentUser.email;
        if (profilePhone) profilePhone.value = currentUser.phone || '';
        if (profileGender) profileGender.value = currentUser.gender || '';
        if (profileConstitution) profileConstitution.value = currentUser.constitution_type || '未测试';
    }
}