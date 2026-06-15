$(document).ready(function() {
    // 当文件选择变化时，在原始视频框中预览
    $('#video-upload').on('change', function(e) {
        var file = e.target.files[0];
        if (file) {
            var url = URL.createObjectURL(file);
            $('#original-video').attr('src', url);
        }
    });

    // 上传视频按钮点击事件
    $('#upload-btn').on('click', function(){
        var fileInput = $('#video-upload')[0];
        if (fileInput.files.length === 0) {
            alert("请先选择一个视频文件！");
            return;
        }
        var file = fileInput.files[0];
        var formData = new FormData();
        formData.append('video', file);

        $.ajax({
            url: '/upload_video/',
            type: 'POST',
            data: formData,
            processData: false,
            contentType: false,
            success: function(response){
                if (response.video_url) {
                    $('#processed-video').attr('src', response.video_url);
                } else {
                    alert("视频处理失败，请重试。");
                }
            },
            error: function(){
                alert("上传或处理视频时出现错误！");
            }
        });
    });
});
