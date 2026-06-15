$(function() {
    $("#send-captcha").click(function() {
        let $this = $(this);
        let email = $("input[name='email']").val();

        // 1. 检查是否输入邮箱
        if (!email) {
            alert("请先输入邮箱");
            return;
        }

        // 2. 正则表达式验证邮箱格式
        let emailPattern = /^[a-zA-Z0-9._-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}$/;
        if (!emailPattern.test(email)) {
            alert("请输入有效的邮箱地址");
            return;
        }

        // 3. 禁用按钮防止重复点击，并提示正在发送
        $this.off('click');
        $this.text('正在发送...');

        // 4. 通过 AJAX 调用后端发送验证码的接口
        $.ajax('/sendemail?email=' + email, {
            method: 'GET',
            success: function(result) {
                console.log(result);
            },
            error: function(error) {    // 注意：jQuery ajax的错误回调属性名应为 error
                console.log(error);
            }
        });
        // 5. 启动 60 秒倒计时，期间按钮显示倒计时数字
        let down = 60; // 倒计时 60 秒
        let interval = setInterval(function() {
            if (down <= 0) {
                // 倒计时结束，恢复按钮文本并重新绑定点击事件
                $this.text('获取验证码');
                $this.on('click', function() {
                    // 这里可以再次触发同样的验证码逻辑
                    // 为了避免代码重复，可以考虑将逻辑封装成函数
                });
                clearInterval(interval);  // 清除倒计时
            } else {
                // 更新倒计时文本
                $this.text(down + ' 秒');
            }
            down--; // 倒计时递减
        }, 1000);
    });
});
