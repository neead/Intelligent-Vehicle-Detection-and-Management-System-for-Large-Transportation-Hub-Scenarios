function drawCamera(camera) {
				// 创建一个 <img> 元素来显示摄像头图片
				const camElement = document.createElement('img');
				camElement.className = 'camera';
				camElement.dataset.cameraId = camera.id;

				camElement.src = "{% static 'image/img.png' %}";

				// 调整图片的尺寸
				camElement.style.width = '30px';
				camElement.style.height = '30px';

				// 根据图片尺寸调整定位，使图片中心对齐点击位置
				camElement.style.left = `${camera.x - 15}px`;
				camElement.style.top = `${camera.y - 15}px`;

				// 设置绝对定位及较高的层级（z-index）
				camElement.style.position = 'absolute';
				camElement.style.zIndex = "999";

				// 绑定点击事件：左键显示摄像头实时画面（这里用 alert 模拟）
				camElement.addEventListener('click', (e) => {
					e.stopPropagation();
					fetch(`/play/${camera.id}/`)
        .then(response => response.json())
        .then(data => {
            if (data.video_url) {
                // 创建视频播放器容器
                const videoPlayerContainer = document.createElement('div');
                videoPlayerContainer.classList.add('video-player-container'); // 添加类名
                videoPlayerContainer.style.position = 'absolute';
                videoPlayerContainer.style.top = `${camera.x}px`;
                videoPlayerContainer.style.left = `${camera.y}px`;
                videoPlayerContainer.style.transform = 'translate(-50%, -50%)';
                videoPlayerContainer.style.zIndex = '1000';

                // 创建视频播放器
                const videoPlayer = document.createElement('video');
                videoPlayer.src = data.video_url;
                videoPlayer.controls = true;
                videoPlayer.style.width = '80%';  // 调整视频大小
                videoPlayer.style.height = 'auto';

                // 创建关闭按钮
                const closeButton = document.createElement('button');
					closeButton.innerHTML = '关闭';
					closeButton.style.position = 'absolute';
					closeButton.style.top = '10px';
					closeButton.style.right = '20px';
					closeButton.style.padding = '5px 10px';
					closeButton.style.backgroundColor = 'red';
					closeButton.style.color = 'white';
					closeButton.style.border = 'none';
					closeButton.style.fontSize = '16px';
					closeButton.style.cursor = 'pointer';

                // 点击关闭按钮时，停止视频播放并移除视频播放器
                closeButton.addEventListener('click', () => {
                    videoPlayer.pause();  // 停止播放
                    videoPlayerContainer.remove();  // 从地图容器中移除视频播放器和关闭按钮
                });

                // 将视频播放器和关闭按钮添加到容器
                videoPlayerContainer.appendChild(videoPlayer);
                videoPlayerContainer.appendChild(closeButton);

                // 将视频播放器容器添加到地图容器
                document.getElementById('mapContainer').appendChild(videoPlayerContainer);

document.getElementById('mapContainer').addEventListener('click', closeVideoPlayer);
                // 播放视频
                videoPlayer.play();
            }
        })
        .catch(error => {
            console.error('播放视频失败:', error);
            alert("加载视频失败");
        });
				});

				// 绑定右键事件：显示摄像头右键菜单，进行修改或删除
				camElement.addEventListener('contextmenu', (e) => {
					e.preventDefault();
					showCameraContextMenu(camera, e.clientX, e.clientY);
				});

				// 将摄像头图片添加到 overlay 层
				document.getElementById('overlay').appendChild(camElement);
}
function closeVideoPlayer() {
    const videoPlayerContainer = document.querySelector('.video-player-container');
    if (videoPlayerContainer) {
        videoPlayerContainer.remove();
    }
}
function insertCameraOnNode(nodeId) {
				removeExistingMenu();
				const node = mapData.nodes.find(n => n.id === nodeId);
				if (!node) return alert("节点未找到");
				showCameraForm(node.x, node.y);
			}
function showCameraForm(x, y, camera) {
    // camera 为 undefined 表示新增，否则为修改
    const isEdit = !!camera;
    const formHtml = `
     {% csrf_token %}
<div class="camera-form-overlay">
<div class="camera-form">
<h3>${isEdit ? '修改' : '新建'}摄像头信息</h3>
<div class="form-group">
  <label>摄像头名称:</label>
  <input type="text" id="camName" value="${isEdit ? camera.name : ''}" required>
</div>
  <div class="form-group">
  <label>所在道路:</label>
  <input type="text" id="roadname" value="${isEdit ? camera.name : ''}" required>
</div>
<div class="form-group">
  <label>IP地址:</label>
  <input type="text" id="camIP" value="${isEdit ? camera.ip : ''}" required>
</div>
 <div class="form-group">

<label>上传视频:</label>
<input type="file" id="video" ${isEdit ? '' : 'required'}>
</div>

<div class="form-group">
  <label>描述:</label>
  <textarea id="camDesc" rows="3" required>${isEdit ? camera.desc : ''}</textarea>
</div>

<button onclick="${isEdit ? `submitModifyCamera(${camera.id})` : `submitNewCamera(${x},${y})`}">确认</button>
<button onclick="cancelCameraForm()">取消</button>
</div>
</div>
`;
    const formContainer = document.createElement('div');
    formContainer.innerHTML = formHtml;

    formContainer.id = 'cameraFormContainer';
    document.body.appendChild(formContainer);
}

function cancelCameraForm() {
    const form = document.getElementById('cameraFormContainer');
    if (form) form.remove();
}

function submitNewCamera(x, y) {
// 去除尾部空格
const name = document.getElementById('camName').value.trim();
const roadname = document.getElementById('roadname').value.trim();
const ip = document.getElementById('camIP').value.trim();
const desc = document.getElementById('camDesc').value.trim();
const videoFile = document.getElementById('video').files[0];

// 简单的验证，确保每个字段都有值
if (!name || !ip || !desc || !videoFile || !roadname) {
return alert("请完整填写摄像头信息");
}

// 创建 FormData 对象，包含所有表单数据和文件
const formData = new FormData();
formData.append('name', name);
formData.append('roadname', roadname);
formData.append('ip', ip);
formData.append('desc', desc);
formData.append('video', videoFile);

// 发送 POST 请求到后端
fetch('/camera/create/', {
method: 'POST',
body: formData,

})
.then(response => response.json())
.then(data => {
if (data.success) {
// 成功后在前端绘制摄像头图标
const camera = {
    id: data.camera.id,
    x,
    y,
    name: data.camera.name,
    ip: data.camera.ip,
    desc: data.camera.desc
};

mapData.cameras.push(camera);
drawCamera(camera);
cancelCameraForm();
}
else {
  alert("添加摄像头失败！");
}
})
.catch(error => {
   console.error("摄像头添加失败:", error);
   alert("发生错误！");
  });
}
function submitModifyCamera(cameraId) {
				const name = document.getElementById('camName').value.trim();
				const ip = document.getElementById('camIP').value.trim();
				const desc = document.getElementById('camDesc').value.trim();
				if (!name || !ip || !desc) {
					return alert("请完整填写摄像头信息");
				}
				//查一下索引
				const camIndex = mapData.cameras.findIndex(c => c.id === cameraId);
				if (camIndex === -1) return alert("摄像头未找到");
				const camera = mapData.cameras[camIndex];
				//更新信息
				camera.name = name;
				camera.ip = ip;
				camera.desc = desc;
				// 更新DOM：移除旧的后重绘
				const camEl = document.querySelector(`[data-camera-id="${camera.id}"]`);
				if (camEl) camEl.remove();
				drawCamera(camera);
				cancelCameraForm();
			}
function showCameraContextMenu(camera, x, y) {
				removeExistingMenu();
				const menu = document.createElement('div');
				menu.className = 'custom-menu';
				menu.style.left = x + 'px';
				menu.style.top = y + 'px';
				menu.innerHTML = `
        <div onclick="editCamera(${camera.id})">修改摄像头信息</div>
        <div onclick="deleteCamera(${camera.id})">删除摄像头</div>
      `;
				document.body.appendChild(menu);
				document.addEventListener('click', function camMenuHandler(e) {
					if (!menu.contains(e.target)) {
						menu.remove();
						document.removeEventListener('click', camMenuHandler);
					}
				});
			}
function editCamera(cameraId) {
            removeExistingMenu();
            const camera = mapData.cameras.find(c => c.id === cameraId);
            if (!camera) return alert("摄像头未找到");
             showCameraForm(camera.x, camera.y, camera);
			}

function deleteCamera(cameraId) {
			if(!confirm("确定要删除摄像头吗？这样也会删除你的摄像头驱动")){
		     	console.log("111")
			   return ;
			}
			  fetch(`/delete_camera/${cameraId}/`, {
        method: 'DELETE',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken') // 确保 Django 处理 CSRF 保护
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            // 1. 更新前端数据
            mapData.cameras = mapData.cameras.filter(c => c.id !== cameraId);
            // 2. 移除摄像头元素
            const camEl = document.querySelector(`[data-camera-id="${cameraId}"]`);
            if (camEl) camEl.remove();
    		removeExistingMenu();
        } else {
            console.error("删除失败:", data.message);
            alert("删除失败：" + data.message);
        }
    })
    .catch(error => console.error("网络错误:", error));
}
