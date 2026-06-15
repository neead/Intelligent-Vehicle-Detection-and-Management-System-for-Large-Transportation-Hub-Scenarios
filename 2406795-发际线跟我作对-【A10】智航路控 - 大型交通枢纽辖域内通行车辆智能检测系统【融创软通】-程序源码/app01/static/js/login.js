// 自动检测用户名或邮箱
document.getElementById('username').addEventListener('input', function() {
    var usernameInput = this.value;
    var submitButton = document.querySelector('button[type="submit"]');

    // 正则表达式检查输入是否为邮箱
    var isEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(usernameInput);

    // 根据输入类型（用户名或邮箱）更新表单提交方式
    if (isEmail) {
        submitButton.innerText = '用邮箱登录';
    } else {
        submitButton.innerText = '用用户名登录';
    }
});
