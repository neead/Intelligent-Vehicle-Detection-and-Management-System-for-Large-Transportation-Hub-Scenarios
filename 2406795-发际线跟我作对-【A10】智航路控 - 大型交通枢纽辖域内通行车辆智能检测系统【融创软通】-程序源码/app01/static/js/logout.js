document.addEventListener("DOMContentLoaded", function () {
    // 饼状图数据
    var ctx = document.getElementById('vehiclePieChart');
    if (ctx) {
        var vehiclePieChart = new Chart(ctx.getContext('2d'), {
            type: 'pie',
            data: {
                labels: ['小轿车', '货车', '公交车'],
                datasets: [{
                    data: [10, 5, 8], // 车辆数量
                    backgroundColor: ['#ff6384', '#36a2eb', '#cc65fe'],
                    hoverBackgroundColor: ['#ff4971', '#1e88e5', '#9a33e5']
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'top' },
                    tooltip: {
                        callbacks: {
                            label: function (tooltipItem) {
                                return tooltipItem.label + ': ' + tooltipItem.raw + '辆';
                            }
                        }
                    }
                }
            }
        });
    }

    // 退出按钮事件
    var logoutBtn = document.getElementById("logoutBtn");
    if (logoutBtn) {
        logoutBtn.onclick = function () {
            window.location.href = logoutUrl;
        };
    }

    // 上传视频函数
    var fileInput = document.getElementById('videoUpload');
    if (fileInput) {
        fileInput.addEventListener("change", function () {
            const file = fileInput.files[0];
            if (file) {
                alert("已选择视频: " + file.name);
            } else {
                alert("请选择一个视频文件上传");
            }
        });
    }
});
