from django.shortcuts import render, HttpResponse, redirect, reverse
from django.http.response import JsonResponse, HttpResponseRedirect
from .models import User,Road,Camera,Entrance,OptimalRoute,End,Road_Vehicle,entry_Vehicle,Event,Vehicle,Driver,Appointment
from .form import registerform, loginform,forgot_passwordform
import string, random
from django.core.mail import send_mail
from django.core.cache import cache
from django.views.decorators.http import require_http_methods
from django.contrib.auth.hashers import make_password,check_password
from datetime import datetime, timedelta, timezone, date
from django.views.decorators.csrf import csrf_exempt
from django.utils.timezone import now, timedelta
from tempfile import NamedTemporaryFile
from io import BytesIO
import torch
import torch.nn as nn
import copy
import time
import os
from datetime import datetime
from.models import  Road_Vehicle
from django.db.models import Avg
from django.utils import timezone
from .models import Event
from django.http import JsonResponse
from django.utils.dateparse import parse_date
from django.utils.dateparse import parse_datetime
from django.db.models import Sum



from ultralytics.nn.tasks import attempt_load_weights
from PIL import Image, ImageDraw, ImageFont
from django.http import HttpResponse
from minio import Minio
from minio.error import S3Error
from .models import Video
from ultralytics import YOLO
from collections import defaultdict
import cv2
import numpy as np
minio_client = Minio(
    endpoint="127.0.0.1:9000",       # MinIO 服务器地址
    access_key="ugS7tjOMZ4ASzuD3lCdx",           # MinIO 访问密钥
    secret_key="rOf0sukj8bUwkVAHwjW9smP2NBTUt8J5Vy0CCnVe",           # MinIO 秘密密钥
    secure=False                       # False 表示使用 HTTP
)

def index(request):
    return render(request, "test.html")
def ui(request):
    return render(request, "ui.html")
def logout(request):
    return render(request, "logout.html")
@require_http_methods(['GET','POST'])
def login(request):
    if request.method == "GET":
        return render(request, "login.html")
    else:
        form = loginform(request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user=User.objects.filter(name=username).first()
            #if user and check_password(password,user.password):
            if username=="admin":
                 return redirect(reverse('index'))
            elif username=="driver":
                return redirect(reverse('ui'))
            else:
                print("密码错误")
                print(form.errors)
                return redirect(reverse('login'))
        else:
            print(form.errors)
            print("表单验证失败")
            return redirect(reverse('login'))
@ require_http_methods(['GET','POST'])
def register(request):
    if request.method=='GET':
        return render(request, "register.html")
    else:
        form =registerform(request.POST)
        print("提出POST")
        if form.is_valid():
            email=form.cleaned_data.get('email')
            username=form.cleaned_data.get('username')
            password=form.cleaned_data.get('password')
            user = User.objects.create(
                email=email,
                name=username,
                password=make_password(password)
            )
            return  redirect(reverse('login'))
        else:
            print("表单验证失败")
            print(form.errors)  # 打印所有错误信息
            return redirect(reverse('register'))


def sendemail(request):
    email=request.GET.get('email')
    if not email:
      return  JsonResponse({"code":400,"message":"必须传递邮箱"})
    #生成验证码
    captcha="".join(random.sample(string.digits,4))
    cache.set(f"captcha_{email}", captcha, timeout=300)
    send_mail("交通管理系统验证码",message=f"您的验证码是：{captcha}",recipient_list=[email],from_email=None)
    return JsonResponse({"code":200,"message":"发送成功"})
@ require_http_methods(['GET','POST'])
def forgot_password(request):
    if request.method=='GET':
        return render(request,'forgot_password.html')
    else:
        form=forgot_passwordform(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
# video_app/views.py（继续添加下面内容）
MINIO_BUCKET = "videos"
def play_video(request, cameraid):
    """
    根据视频记录生成预签名 URL 并渲染播放页面
    """
    print('开始凑月')
    try:
        video = Video.objects.get(cameraid=cameraid)
        camera=Camera.objects.get(id=cameraid)
        road=Road.objects.get(id=camera.road_id)
    except Video.DoesNotExist:
        print("没有视频")
        return HttpResponse("未找到视频", status=404)
    try:
        # 生成预签名 URL，有效期设为2小时（可根据需要调整）
        presigned_url = minio_client.get_presigned_url(
            method="GET",
            bucket_name=MINIO_BUCKET,
            object_name=video.file_name,
            expires=timedelta(hours=2)
        )
    except S3Error as err:
        return HttpResponse(f"生成预签名 URL 失败：{err}", status=500)
    return JsonResponse({
        "video_url": presigned_url,
        "lng": camera.lng,
        'lat':camera.lat,
        "roadName": road.name
    })
@csrf_exempt  # 开发时使用，正式环境建议使用 CSRF Token
def create_camera(request):
    if request.method == 'POST':
        print('create_camera 被调用')
        cameraName = request.POST.get('cameraName')
        lng = request.POST.get('lng')
        lat=  request.POST.get('lat')
        desc = request.POST.get('desc')
        roadName = request.POST.get('roadName')
        video_file = request.FILES.get('video')
        original_name = video_file.name
        # 获取道路对象
        road = Road.objects.filter(name=roadName).first()
        # 将视频流传递给 OpenCV
        if road:
            camera = Camera.objects.create(
                road=road,
                cameraName=cameraName,
                lat=lat,
                lng=lng,
                desc=desc,
                filename=original_name,
            )
        if video_file:
            # 处理视频文件
            timestamp = int(time.time())
            original_name = video_file.name
            file_ext = os.path.splitext(original_name)[1]
            unique_file_name = f"{camera.id}_{timestamp}_{os.path.splitext(original_name)[0]}{file_ext}"

            try:
                file_data = video_file.read()
                file_size = len(file_data)
                file_stream = BytesIO(file_data)
                # 上传到 MinIO 存储
                minio_client.put_object(
                    bucket_name=MINIO_BUCKET,
                    object_name=unique_file_name,
                    data=file_stream,
                    length=file_size,
                    content_type=video_file.content_type
                )
                # 获取视频的访问 URL
                video_url = minio_client.presigned_get_object(MINIO_BUCKET, unique_file_name)
                Video.objects.create(title=video_file, file_name=unique_file_name,cameraid=camera.id,file_url=video_url)
                return JsonResponse({'success': True, 'camera': {
                    'cameraName':cameraName,
                    'lat':lat,
                    'lng':lng,
                    'desc': camera.desc,
                    'id':camera.id,
                    'roadName':roadName,
                    'filename':original_name
                }})
            except S3Error as err:
                return JsonResponse({'success': False, 'message': f"上传失败：{err}"}, status=500)

        return JsonResponse({'success': False, 'message': '道路不存在或视频文件未上传'})

    return JsonResponse({'success': False, 'message': '无效请求'}, status=400)


def process_model(request):
    if request.method == 'POST':
        video_file = request.FILES.get('video')
        roadName=request.POST.get('roadName')
        print(roadName)
        if not video_file:
            return JsonResponse({'error': '没有上传视频文件'}, status=400)
        temp_video_path = None
        try:
            # 保存临时文件
            with NamedTemporaryFile(delete=False, suffix=os.path.splitext(video_file.name)[1]) as temp_file:
                temp_file.write(video_file.read())
                temp_video_path = temp_file.name

            # 处理视频
            road = Road.objects.filter(name=roadName).first()
            print(temp_video_path)
            result_data = process_video1(temp_video_path)
            print(len(result_data.get('stopped_vehicles',[])))
            for vehicle in result_data.get("stopped_vehicles", []):
                stopped_time = vehicle.get("stopped_time", 0)
                now_vehicle = entry_Vehicle.objects.order_by('?').first()
                # 根据静止时间划分等级：小于30秒为三级，30~60秒为二级，超过60秒为一级
                if stopped_time > 60:
                    level = '一级'
                elif stopped_time > 30:
                    level = '二级'
                else:
                    level = '三级'
                title = f"车辆静止告警"
                desc = f"车辆 {vehicle['class_name']} (车牌号: {now_vehicle.carno}) 静止了 {stopped_time:.1f} 秒。"
                # 使用 Event 模型创建事件（车牌号字段这里存放 track_id 作为标识）
                Event.objects.create(
                    title=title,
                    road=road,
                    level=level,
                    desc=desc,
                    carno=now_vehicle.carno
                )
            for d_vehicle in result_data.get("dangerous_vehicles", []):
                now_vehicle = entry_Vehicle.objects.order_by('?').first()
                title = f"危险品运输车辆警示"
                desc = f"检测到危险品运输车辆 {d_vehicle['class_name']} (车牌号: {now_vehicle.carno}), 置信度: {d_vehicle['confidence']}."
                # 危险品运输车辆事件统一设为一级
                Event.objects.create(
                    title=title,
                    road=road,
                    level='一级',
                    desc=desc,
                    carno=now_vehicle.carno
                )
            Road_Vehicle.objects.create(
                road=road,
                congestion=result_data.get("avg_congestion", 0),
                traffic_flow=result_data.get("total_vehicles", 0),
                car=result_data.get("class_counts", {}).get("car", 0),
                bus=result_data.get("class_counts", {}).get("bus", 0),
                van=result_data.get("class_counts", {}).get("van", 0),
                truck=result_data.get("class_counts", {}).get("truck", 0),
                dangerous=result_data.get("class_counts", {}).get("dangers", 0),
                count=sum(result_data.get("class_counts", {}).values())
            )
            return JsonResponse({'message': '模型处理完成', 'result':result_data })

        except Exception as e:
            # 异常处理
            import traceback
            traceback.print_exc()
            return JsonResponse({'error': str(e)}, status=500)

        finally:
            # 确保删除临时文件
            if temp_video_path and os.path.exists(temp_video_path):
                try:
                    os.remove(temp_video_path)
                except PermissionError:
                    # 如果文件被占用，稍后重试（可选）
                    pass
                except Exception as e:
                    print(f"删除临时文件失败: {e}")

    return JsonResponse({'error': '请求方法不支持'}, status=405)
def process_video1(video_path):
    model11 = YOLO(r'D:\download\test1_final\test1\models\best43.pt')
    class_list = model11.names
    custom_conf_threshold = {
        0: 0.4,  # car
        1: 0.8,  # bus
        2: 0.7,  # van
        3: 0.7,  # truck
        4: 0.9,  # dangers
    }
    def is_valid_detection(class_idx, conf):
        threshold = custom_conf_threshold.get(class_idx, 0.5)
        return conf >= threshold

    # 拥堵区域判断函数（下半部分区域）
    def is_in_congestion_zone(cy, frame_height):
        return cy > frame_height // 2

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise Exception("无法打开视频文件")

    try:
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        video_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        line_y_red = video_height // 2

        class_counts = defaultdict(int)
        crossed_ids = set()
        frame_count = 0
        # 字典，用于追踪车辆的位置和静止时间
        vehicle_last_position = {}
        vehicle_stopped_time = {}
        stop_threshold = 100  # 车辆静止超过多少帧触发报警

        segment_congestion = []
        stopped_vehicles = []  # 用于记录静止车辆信息
        dangerous_vehicles = []

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frame_count += 1

            # YOLO 跟踪检测
            results = model11.track(
                frame,
                persist=True,
                conf=0.05,
                iou=0.8,
                tracker="bytetrack.yaml",
                classes=[0, 1, 2, 3, 4],
                max_det=500,
                agnostic_nms=True,
            )

            vehicle_positions = []
            congestion_value = 0

            # 安全处理检测结果
            if results[0].boxes.data is not None:
                boxes = results[0].boxes.xyxy.cpu()
                track_ids = results[0].boxes.id.int().cpu().tolist()
                class_indices = results[0].boxes.cls.int().cpu().tolist()
                confidences = results[0].boxes.conf.cpu()

                for box, track_id, class_idx, conf in zip(boxes, track_ids, class_indices, confidences):
                    if not is_valid_detection(class_idx, conf):
                        continue
                    x1, y1, x2, y2 = map(int, box)
                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2
                    class_name = class_list[class_idx]
                    confidence_score = round(conf.item(), 2)
                    vehicle_positions.append((cx, cy))

                    if class_idx == 4:
                        dangerous_vehicles.append({
                            "track_id": track_id,
                            "class_name": class_name,
                            "confidence": confidence_score
                        })


                    if track_id in vehicle_last_position:
                        last_position = vehicle_last_position[track_id]
                        distance_moved = np.sqrt((cx - last_position[0]) ** 2 + (cy - last_position[1]) ** 2)

                        if distance_moved < 5:  # 车辆被认为静止
                            if track_id not in vehicle_stopped_time:
                                vehicle_stopped_time[track_id] = time.time()
                            else:
                                # 检查车辆是否静止超过了设定的时间
                                stopped_time = time.time() - vehicle_stopped_time[track_id]
                                if stopped_time > stop_threshold:
                                    # 记录静止车辆和停车时间
                                    stopped_vehicles.append({
                                        "track_id": track_id,
                                        "stopped_time": stopped_time,
                                        "class_name": class_name
                                    })
                        else:
                            vehicle_stopped_time.pop(track_id, None)  # 如果车辆有移动，重置静止时间
                    vehicle_last_position[track_id] = (cx, cy)

                    if cy > line_y_red and track_id not in crossed_ids:
                        crossed_ids.add(track_id)
                        class_counts[class_name] += 1

                # 计算拥堵值
                vehicles_in_zone = sum(1 for cx, cy in vehicle_positions if is_in_congestion_zone(cy, video_height))

                if vehicles_in_zone >= 15:
                    congestion_value = 4
                elif vehicles_in_zone >= 6:
                    congestion_value = 3
                elif vehicles_in_zone >= 3:
                    congestion_value = 2
                else:
                    congestion_value = 1

                segment_congestion.append(congestion_value)

    finally:
        cap.release()

    # 计算平均拥堵值
    avg_congestion = int(np.mean(segment_congestion)) if segment_congestion else 0
    return {
        "avg_congestion": avg_congestion,
        "class_counts": dict(class_counts),
        "total_vehicles": sum(class_counts.values()),
        "stopped_vehicles": stopped_vehicles,  # 返回静止停车的车辆信息
        "dangerous_vehicles": dangerous_vehicles
    }


def delete_camera(request, cameraid):
    if request.method == 'DELETE':
        try:
            # 获取摄像头对象
            camera=Camera.objects.filter(id=cameraid)
            video = Video.objects.filter(cameraid=cameraid).first()
            video_filename = video.file_name  # 这里假设数据库存储了 MinIO 的文件名

            # 先删除 MinIO 上的视频文件
            if video_filename:
                try:
                    minio_client.remove_object("videos", video_filename)
                    print(f"MinIO: 已删除文件 {video_filename}")
                except Exception as e:
                    print(f"MinIO: 删除 {video_filename} 失败 - {e}")
                    return JsonResponse({"status": "error", "message": f"删除视频失败: {e}"}, status=500)

            # 删除数据库中的摄像头记录
            video.delete()
            camera.delete()
            print("数据库: 删除摄像头成功")

            return JsonResponse({'status': 'success'})

        except Camera.DoesNotExist:
            return JsonResponse({"status": "error", "message": "摄像头不存在"}, status=404)

    return JsonResponse({"status": "error", "message": "无效请求"}, status=400)

@csrf_exempt  # 开发时使用；生产环境建议正确处理 CSRF
def update_camera(request, camera_id):
    if request.method == 'POST':
        try:
            camera = Camera.objects.get(id=camera_id)
        except Camera.DoesNotExist:
            return JsonResponse({'success': False, 'message': '摄像头不存在'}, status=404)
        # 从 POST 数据中获取更新内容
        name = request.POST.get('name')
        lng = request.POST.get('lng')
        lat=request.POST.get('lat')
        desc = request.POST.get('desc')
        roadname = request.POST.get('roadname')
        original_name=request.POST.get('original_name')

        # 查找对应道路
        road = Road.objects.filter(name=roadname).first()
        if not road:
            return JsonResponse({'success': False, 'message': '道路不存在'}, status=400)

        # 更新摄像头基础信息
        camera.name = name
        camera.lat=lat
        camera.lng=lng
        camera.desc = desc
        camera.road = road
        camera.save()
        # 处理视频更新：如果有新上传的视频文件，则更新 MinIO 和视频记录；否则保持原有记录
        video_file = request.FILES.get('video')
        if video_file:
            timestamp = int(time.time())
            original_name = video_file.name
            file_ext = os.path.splitext(original_name)[1]
            unique_file_name = f"{camera.id}_{timestamp}_{os.path.splitext(original_name)[0]}{file_ext}"

            try:
                file_data = video_file.read()
                file_size = len(file_data)
                file_stream = BytesIO(file_data)

                # 上传新视频到 MinIO
                minio_client.put_object(
                    bucket_name=MINIO_BUCKET,
                    object_name=unique_file_name,
                    data=file_stream,
                    length=file_size,
                    content_type=video_file.content_type
                )
                # 生成视频访问 URL
                video_url = minio_client.presigned_get_object(MINIO_BUCKET, unique_file_name)
                camera.file_name=original_name
                # 更新或创建视频记录
                video_obj = Video.objects.filter(cameraid=camera.id).first()

                if video_obj:
                    video_filename = video_obj.file_name
                    if video_filename:
                        try:
                            minio_client.remove_object("videos", video_filename)
                            print(f"MinIO: 已删除文件 {video_filename}")
                        except Exception as e:
                            print(f"MinIO: 删除 {video_filename} 失败 - {e}")
                            return JsonResponse({"status": "error", "message": f"删除视频失败: {e}"}, status=500)
                    video_obj.title = original_name
                    video_obj.file_name = unique_file_name
                    video_obj.save()
                else:
                    Video.objects.create(title=original_name, file_name=unique_file_name, cameraid=camera.id)
            except S3Error as err:
                return JsonResponse({'success': False, 'message': f"视频上传失败：{err}"}, status=500)
        else:
            # 如果没有新视频，则尝试获取当前视频记录的访问 URL
            video_obj = Video.objects.filter(cameraid=camera.id).first()
            if video_obj:
                video_url = minio_client.presigned_get_object(MINIO_BUCKET, video_obj.file_name)
            else:
                video_url = ""
        # 返回更新后的摄像头信息
        return JsonResponse({'success': True, 'camera': {
            'id': camera.id,
            'name': camera.name,
            'lat':lat,
            'lng':lng,
            'desc': camera.desc,
            'roadname': roadname,
            'filename':original_name
        }})

    return JsonResponse({'success': False, 'message': '无效请求'}, status=400)
def  index(request):
    return render (request,'index.html')
def get_random_video_url(request):
    video_urls = get_video_urls_from_minio()  # 获取 MinIO 中的所有视频 URL
    if video_urls:
        # 随机选择一个视频 URL
        random_video_url = random.choice(video_urls)
        return JsonResponse({'success': True, 'video_url': random_video_url})
    else:
        return JsonResponse({'success': False, 'message': '没有找到视频文件'})
def get_video_urls_from_minio():
    # 获取存储桶中的所有视频文件列表
    video_urls = []
    try:
        # 假设视频都存储在一个名为 "videos" 的桶中
        objects = minio_client.list_objects('videos', recursive=True)
        for obj in objects:
            # 生成视频文件的预签名 URL
            url = minio_client.presigned_get_object('videos', obj.object_name)
            video_urls.append(url)
    except Exception as e:
        print(f"错误: {e}")
    return video_urls
def create_road(request,roadId):
    if request.method == 'POST':
        # 获取 FormData 中的数据
        print('21')
        road_name = request.POST.get('roadName')
        road_length = request.POST.get('roadLength')
        startPoint_lng = request.POST.get('startPoint_lng')
        startPoint_lat = request.POST.get('startPoint_lat')
        endPoint_lng = request.POST.get('endPoint_lng')
        endPoint_lat = request.POST.get('endPoint_lat')
        desc=request.POST.get('desc')

        # 数据验证（可以根据需要添加更多验证）
        if not road_name or not road_length:
            print("adad ")
            print(road_name)
            print(road_length)
            return JsonResponse({'success': False, 'message': '道路名称和长度不能为空'})
        # 创建新的道路记录
        try:
            print('111')
            road = Road.objects.create(
                name=road_name,
                length=road_length,
                startPoint_lng=startPoint_lng,
                startPoint_lat=startPoint_lat,
                endPoint_lng=endPoint_lng,
                endPoint_lat=endPoint_lat,
                desc=desc
            )
            return JsonResponse({
                'success': True,
                'message': '道路信息创建成功',
                'road': {
                    'id': road.id,
                    'roadName': road.name,
                    'roadLength': road.length,
                    'startPoint_lng': road.startPoint_lng,
                    'startPoint_lat': road.startPoint_lat,
                    'endPoint_lng': road.endPoint_lng,
                    'endPoint_lat': road.endPoint_lat,
                    'desc':desc
                }
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'创建失败: {str(e)}'})

    return JsonResponse({'success': False, 'message': '请求方式不正确'})
def delete_road(request, roadId):
    if request.method == 'DELETE':
        try:
            road = Road.objects.get(id=roadId)
            road.delete()
            return JsonResponse({'success': True, 'message': '道路删除成功'})
        except Road.DoesNotExist:
            return JsonResponse({'success': False, 'message': '未找到该道路'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)
    else:
        return JsonResponse({'success': False, 'message': '仅支持 DELETE 请求'}, status=405)
def update_road(request, roadId):
    if request.method == 'POST':
        print(122211)
        name = request.POST.get('roadName')
        length = request.POST.get('roadLength')
        desc = request.POST.get('desc')

        if not name or not length:
            return JsonResponse({'success': False, 'message': '道路名称和长度不能为空'})

        # 获取现有道路对象
        try:
            road = Road.objects.get(id=roadId)
        except Road.DoesNotExist:
            return JsonResponse({'success': False, 'message': '道路不存在'})

        # 更新道路信息
        road.name = name
        road.length = length
        road.desc = desc
        road.save()

        # 返回更新后的道路信息
        return JsonResponse({
            'success': True,
            'message': '道路信息更新成功',
            'road': {
                'id': road.id,
                'roadName': road.name,
                'roadLength': road.length,
                'desc':desc
            }
        })

    return JsonResponse({'success': False, 'message': '请求方式不正确'})

def load_data(request):
    if request.method == 'GET':
        # 查询所有道路信息
        roads_qs = Road.objects.all()
        print("查询到道路数量:", roads_qs.count())
        roads = []
        for road in roads_qs:
            road_vehicle_stats = Road_Vehicle.objects.filter(road=road).first()
            if road_vehicle_stats:  # 确保存在记录
                congestion = road_vehicle_stats.congestion  # 获取拥堵情况
            else:
                congestion = 0  # 如果没有记录，使用默认值 0
            roads.append({
                "id": road.id,
                "roadName": road.name,  # 道路名称字段假设为 name
                "roadLength": road.length,  # 道路长度
                "Congestion": congestion,  # 拥堵情况
                'desc':road.desc,
                "startPoint_lng": road.startPoint_lng,
                "startPoint_lat": road.startPoint_lat,
                "endPoint_lng": road.endPoint_lng,
                "endPoint_lat": road.endPoint_lat,
            })

        # 查询所有摄像头信息
        cameras_qs = Camera.objects.all()
        cameras = []
        for cam in cameras_qs:
            cameras.append({
                "id": cam.id,
                "cameraName": cam.cameraName,
                "roadName": cam.road.name if cam.road else "",
                "lng": cam.lng,
                "lat": cam.lat,
                "desc": cam.desc,
                'filename':cam.filename,
            })
        entrances_qs = Entrance.objects.all()
        entrances = []
        for ent in entrances_qs:
            entrances.append({
                "id": ent.id,
                "name": ent.name,
                "lng": ent.lng,
                "lat": ent.lat,
                "desc": ent.desc,
            })

        # 查询所有终点信息
        ends_qs = End.objects.all()
        ends = []
        for end in ends_qs:
            ends.append({
                "id": end.id,
                "name": end.name,
                "lng": end.lng,
                "lat": end.lat,
                "desc": end.desc,
            })
        # 构造返回的数据字典
        data = {
            "roads": roads,
            "cameras": cameras,
            "entrances": entrances,
            "ends": ends,
            # 如果有其它数据（如 nodes、entrances、endpoints）可一并返回
        }
        return JsonResponse(data)
    else:
        return JsonResponse({'success': False, 'message': '仅支持GET请求'}, status=405)


def build_graph():
    """
    构造图，节点用 "lng,lat" 字符串表示。
    权重 = road.length * (1 + alpha * (road.congestion / 100))
    """
    graph = {}
    alpha = 0.5  # 拥堵系数，可根据需要调整
    roads_qs = Road.objects.all()
    for road in roads_qs:
        node1 = f"{road.startPoint_lng},{road.startPoint_lat}"
        node2 = f"{road.endPoint_lng},{road.endPoint_lat}"
        try:
            length = float(road.length)
        except:
            length = 0
        try:
            congestion = float(road.congestion)
        except:
            congestion = 0
        weight = length * (1 + alpha * (congestion / 100.0))
        if node1 not in graph:
            graph[node1] = []
        if node2 not in graph:
            graph[node2] = []
        # 假设道路是双向的
        graph[node1].append((node2, weight, road))
        graph[node2].append((node1, weight, road))
    return graph


def dijkstra(graph, start, end):
    distances = {node: float('inf') for node in graph}
    previous = {node: None for node in graph}
    distances[start] = 0
    queue = [(0, start)]

    while queue:
        # 简单排序取出距离最小的节点
        queue.sort(key=lambda x: x[0])
        dist, current = queue.pop(0)
        if current == end:
            break
        for neighbor, weight, road in graph.get(current, []):
            alt = dist + weight
            if alt < distances[neighbor]:
                distances[neighbor] = alt
                previous[neighbor] = (current, road)
                queue.append((alt, neighbor))

    if distances[end] == float('inf'):
        return None, None

    # 反向构造路径：返回一系列 Road 对象
    path = []
    current = end
    while previous[current] is not None:
        prev_node, road = previous[current]
        path.append(road)
        current = prev_node
    path.reverse()
    return path, distances[end]


def shortest_path(request):
    """
    GET 请求接口示例：/shortest_path/?start=lng1,lat1&end=lng2,lat2
    返回最优路径的道路列表和总成本
    """
    if request.method == 'GET':
        start_param = request.GET.get('start')
        end_param = request.GET.get('end')
        userid=request.GET.get('userid')
        if not start_param or not end_param:
            return JsonResponse({'success': False, 'message': '缺少起点或终点参数'}, status=400)

        start = start_param.strip()
        end = end_param.strip()
        start_lng, start_lat = start.split(',')
        end_lng, end_lat = end.split(',')
        graph = build_graph()
        if start not in graph or end not in graph:
            return JsonResponse({'success': False, 'message': '起点或终点不在图中'}, status=404)

        path, total_cost = dijkstra(graph, start, end)
        if path is None:
            return JsonResponse({'success': False, 'message': '未找到最优路径'}, status=404)
        roads_data = [{
            'id': road.id,
            'roadName': road.name,
            'roadLength': road.length,
            'Congestion': road.congestion,
            'startPoint_lng': road.startPoint_lng,
            'startPoint_lat': road.startPoint_lat,
            'endPoint_lng': road.endPoint_lng,
            'endPoint_lat': road.endPoint_lat,
        } for road in path]
        optimal_route = OptimalRoute.objects.create(
            user_id=userid,
            start_point_lng=start_lng,
            start_point_lat=start_lat,
            end_point_lng=end_lng,
            end_point_lat=end_lat,
            total_length=total_cost,
        )
        # 将路径中的每条Road添加到optimal_route的roads字段中
        for road in path:
            optimal_route.roads.add(road)
        optimal_route.save()
        return JsonResponse({
            'success': True,
            'roads': roads_data,
            'total_cost': total_cost
        })
    else:
        return JsonResponse({'success': False, 'message': '仅支持GET请求'}, status=405)
def get_roads(request):
    if request.method == 'GET':
        roads = Road.objects.all()
        roads_list = [{"id": road.id, "name": road.name} for road in roads]
        return JsonResponse({"roads": roads_list})
    else:
        return JsonResponse({"success": False, "message": "仅支持GET请求"}, status=405)
def create_Entrance(request):
    if request.method == 'POST':
        print('111')
        name = request.POST.get('name')
        desc=request.POST.get('desc')
        lng = request.POST.get('lng')
        lat = request.POST.get('lat')
        entrance = Entrance.objects.create(name=name, desc=desc, lng=lng, lat=lat)
        return JsonResponse({'success': True, 'entrance': {
            'id': entrance.id,
            'name': entrance.name,
            'desc': entrance.desc,
            'lng': lng,
            'lat': lat,
        }})
    return JsonResponse({'success': False, 'error': '只接受POST请求'})
def create_End(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        desc = request.POST.get('desc')
        lng = request.POST.get('lng')
        lat = request.POST.get('lat')
        end = End.objects.create(name=name,desc=desc,lng=lng,lat=lat)
        return JsonResponse({'success': True, 'end': {
            'id': end.id,
            'name': end.name,
            'desc':end.desc,
            'lng':lng,
            'lat':lat,
        }})
    return JsonResponse({'success': False, 'error': '只接受POST请求'})


def update_Entrance(request,entranceId):
    if request.method == 'POST':
        print('pppp')
        name = request.POST.get('name')
        lng = request.POST.get('lng')
        lat = request.POST.get('lat')
        desc = request.POST.get('desc')
        if not name:
            return JsonResponse({"success": False, "error": "入口名称不能为空"})
        try:
            entrance = Entrance.objects.get(id=entranceId);
            entrance.name = name
            entrance.lng = lng
            entrance.lat = lat
            entrance.desc = desc
            entrance.save()
            entrance_data = {
                "id": entrance.id,
                "name": entrance.name,
                "lng": entrance.lng,
                "lat": entrance.lat,
                "desc": entrance.desc
            }
            return JsonResponse({"success": True, "entrance": entrance_data})
        except Entrance.DoesNotExist:
            return JsonResponse({"success": False, "error": "入口不存在"})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False, "error": "请求方式错误"})

def update_End(request,endId):
    if request.method == 'POST':
        print('pppp')
        name = request.POST.get('name')
        lng = request.POST.get('lng')
        lat = request.POST.get('lat')
        desc = request.POST.get('desc')
        if not name:
            return JsonResponse({"success": False, "error": "入口名称不能为空"})
        try:
            end = End.objects.get(id=endId);
            end.name = name
            end.lng = lng
            end.lat = lat
            end.desc = desc
            end.save()
            end_data = {
                "id": end.id,
                "name": end.name,
                "lng": end.lng,
                "lat": end.lat,
                "desc": end.desc
            }
            return JsonResponse({"success": True, "end": end_data})
        except Entrance.DoesNotExist:
            return JsonResponse({"success": False, "error": "入口不存在"})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False, "error": "请求方式错误"})
def delete_End(request,endId):
    if request.method == 'POST':
        try:
            end = End.objects.get(id=endId)
            end.delete()
            return JsonResponse({"success": True})
        except End.DoesNotExist:
            return JsonResponse({"success": False, "error": "终点不存在"})
    return JsonResponse({"success": False, "error": "请求方式错误"})
def delete_Entrance(request,entranceId):
    if request.method == 'POST':
        try:
            end =Entrance.objects.get(id=entranceId)
            end.delete()
            return JsonResponse({"success": True})
        except End.DoesNotExist:
            return JsonResponse({"success": False, "error": "终点不存在"})
    return JsonResponse({"success": False, "error": "请求方式错误"})
def car_list(request):
    cars = entry_Vehicle.objects.all().order_by('-entry_time')[:20].values("id", "carno", "company", "entry_time","category")
    car_list_data = []
    for car in cars:
        car['entry_time'] = car['entry_time'].strftime('%H点%M分')  # 格式化时间为“小时点分钟分”
        car_list_data.append(car)
    return JsonResponse({"data": car_list_data})
def vehicle_fenlei(request):
    today = now().date()
    yesterday = today - timedelta(days=1)
    today_data = Road_Vehicle.objects.filter(date=today).last()
    yesterday_data = Road_Vehicle.objects.filter(date=yesterday).last()

    def calc_change(today_val, yesterday_val):
        """
        根据今天和昨天的值，计算百分比变化，并返回带颜色和箭头的 HTML 字符串。
        上升：绿色；下降：红色；无变化：灰色。
        """
        if yesterday_val == 0:
            if today_val > 0:
                return '<span style="color: green;">↑ 100%</span>'
            elif today_val < 0:
                return '<span style="color: red;">↓ 100%</span>'
            else:
                return '<span style="color: grey;">— 0%</span>'

        change = ((today_val - yesterday_val) / yesterday_val) * 100

        if change > 0:
            # 上升，绿色箭头和数字
            return f'<span style="color: green;">↑ {abs(change):.1f}%</span>'
        elif change < 0:
            # 下降，红色箭头和数字
            return f'<span style="color: red;">↓ {abs(change):.1f}%</span>'
        else:
            # 无变化，灰色平箭头或直接显示“— 0%”
            return '<span style="color: grey;">— 0%</span>'

    if today_data and yesterday_data:
        result = {
            "car": today_data.car,
            "car_change": calc_change(today_data.car, yesterday_data.car),
            "bus": today_data.bus,
            "bus_change": calc_change(today_data.bus, yesterday_data.bus),
            "van": today_data.van,
            "van_change": calc_change(today_data.van, yesterday_data.van),
            "truck": today_data.truck,
            "truck_change": calc_change(today_data.truck, yesterday_data.truck),
            "dangerous": today_data.dangerous,
            "dangerous_change": calc_change(today_data.dangerous, yesterday_data.dangerous),
        }
    else:
        # 如果今天或昨天数据缺失，默认返回0或不变
        result = {
            "car": today_data.car if today_data else 0,
            "car_change": "0%",
            "van": today_data.van if today_data else 0,
            "van_change": "0%",
            "truck": today_data.truck if today_data else 0,
            "truck_change": "0%",
            "dangerous": today_data.dangerous if today_data else 0,
            "dangerous_change": "0%",
            "bus": today_data.bus if today_data else 0,
            "bus_change": "0%",
        }
    return JsonResponse(result)

    # cv2.destroyAllWindows()


def get_events(request):
    if request.method == 'GET':
        # 获取所有事件
        events = Event.objects.all().order_by('-event_time')[:20].values('id','title', 'level', 'event_time', 'desc','carno')
        # 格式化时间字段
        event_data = []

        for event in events:
            event_data.append({
                'id' :event['id'],
                'title': event['title'],
                'level': event['level'],
                'time': event['event_time'].strftime('%y-%m-%d/%H:%M'),
                'localize_title': event['carno'],  # 描述作为本地化标题
                'localize_msg': event['desc']  # 车牌号作为消息
            })
        return JsonResponse(event_data, safe=False)
def car_detail(request):
    carno = request.GET.get('carno')
    print(carno)
    try:
        vehicle = Vehicle.objects.select_related('driver').get(carno=carno)
        driver = vehicle.driver

        # 计算年龄
        today = date.today()
        age = today.year - driver.date_of_birth.year - ((today.month, today.day) < (driver.date_of_birth.month, driver.date_of_birth.day))

        data = {
            "carno": vehicle.carno,
            "company": vehicle.company,
            "category": vehicle.category,
            "content": "未知",  # 如果有 transport content 字段也可改
            "driver_name": driver.name,
            "driver_license": driver.license_number,
            "driver_contact": driver.phone,
            "driver_age": age,
        }
    except Vehicle.DoesNotExist:
        data = {
            "carno": carno,
            "company": "未知",
            "category": "未知",
            "content": "未知",
            "driver_name": "未知",
            "driver_license": "未知",
            "driver_contact": "未知",
            "driver_age": "未知",
        }

    return JsonResponse(data)


def get_flow_data(request):
    # 获取今天的日期（注意根据你的时区设置）
    now = timezone.now()
    today = now.date()
    # 统计各时段车辆数量
    segment1 = entry_Vehicle.objects.filter(
        entry_time__date=today,
        entry_time__hour__gte=6,
        entry_time__hour__lt=9
    ).count()

    segment2 = entry_Vehicle.objects.filter(
        entry_time__date=today,
        entry_time__hour__gte=9,
        entry_time__hour__lt=12
    ).count()

    segment3 = entry_Vehicle.objects.filter(
        entry_time__date=today,
        entry_time__hour__gte=12,
        entry_time__hour__lt=18
    ).count()
    segment4 = entry_Vehicle.objects.filter(
        entry_time__date=today,
        entry_time__hour__gte=18,
        entry_time__hour__lt=24
    ).count()
    total = segment1 + segment2 + segment3 + segment4
    data = {
        'total': total,
        'segment1': segment1,
        'segment2': segment2,
        'segment3': segment3,
        'segment4': segment4,
    }
    return JsonResponse(data)


def searchCars(request):
    car_plate = request.GET.get('car', '').strip()
    print(car_plate)
    if car_plate:
        vehicles = entry_Vehicle.objects.filter(carno__icontains=car_plate)
    else:
        vehicles = entry_Vehicle.objects.all()

    data = [
        {
            'carno': vehicle.carno,
            'company': vehicle.company,
            'category': vehicle.category,
            'entry_time': vehicle.entry_time.strftime('%H:%M') if vehicle.entry_time else ''
        }
        for vehicle in vehicles
    ]
    return JsonResponse({'data': data})


def get_appointments(request):
    # 获取最新的10条预约
    appointments = Appointment.objects.all().order_by('-time')[:10]
    # 生成预约信息列表
    appointment_data = []
    for appointment in appointments:
        vehicle = appointment.optimal_route.vehicle
        driver = vehicle.driver  # 通过车辆获取司机信息

        appointment_data.append({
            "id": appointment.id,
            "name": driver.name,
            "phone": driver.phone,
            "destination": appointment.optimal_route.destination,
            "time": appointment.time.strftime('%m-%d %H:%M')  # 格式化时间
        })

    return JsonResponse({"appointments": appointment_data})


import datetime
from django.http import JsonResponse
from .models import Appointment

def get_appointment_details(request):
    try:
        appointment_id = request.GET.get('appointmentId')
        appointment = Appointment.objects.get(id=appointment_id)

        optimal_route = appointment.optimal_route
          # 获取最优路径经过的所有道路
        roads = optimal_route.roads.all()
        print(len(roads))
        # 从最优路径中获取车辆和司机信息
        vehicle = optimal_route.vehicle
        driver = vehicle.driver

        # 计算司机年龄（若 date_of_birth 存在）
        today = datetime.date.today()
        if driver.date_of_birth:
            age = today.year - driver.date_of_birth.year - (
                (today.month, today.day) < (driver.date_of_birth.month, driver.date_of_birth.day)
            )
        else:
            age = None

        response_data = {
            'appointment': {
                'name': driver.name,                         # 司机姓名
                'phone': driver.phone,                       # 司机电话
                'time': appointment.time.strftime('%Y-%m-%d %H:%M:%S'),  # 预约时间格式化
                'destination': optimal_route.destination,    # 目的地（从最优路径获取）
                'startname': optimal_route.startname,          # 起点名称（从最优路径获取）
                'driver_license': driver.license_number,       # 司机驾驶证号
                'driver_contact': driver.phone,                # 司机联系方式（这里使用 phone 字段）
                'driver_age': age,
                'carno':vehicle.carno# 司机年龄
            },
            'roads': [
                {
                    'name': road.name,
                    # 如果需要，可以扩展添加其他道路字段，例如起点、终点等
                    'start': road.startPoint_lng, 'end': road.endPoint_lng
                }
                for road in roads
            ],
        }

        return JsonResponse(response_data)

    except Appointment.DoesNotExist:
        return JsonResponse({'error': 'Appointment not found'}, status=404)


from django.http import JsonResponse, Http404
from django.shortcuts import get_object_or_404
from .models import Event, Vehicle, Driver


def get_event_details(request):
    # 获取事件 ID
    event_id = request.GET.get('id')
    print(event_id)
    if not event_id or event_id.lower() == 'null':
        return JsonResponse({'error': '无效的事件ID'}, status=400)

    try:
        # 根据事件ID获取事件对象
        event = Event.objects.filter(id=event_id).first()
        roadname= event.road.name
        if not event:
            return JsonResponse({'error': '未找到对应事件'}, status=404)

        carno = event.carno
        print(carno)
        # 根据车牌号获取车辆对象
        vehicle = Vehicle.objects.filter(carno=carno).first()
        if not vehicle:
            print('没车')
            return JsonResponse({'error': '未找到车辆信息'}, status=404)
        else:
            print('youche')
        # 获取车辆对应的司机对象
        driver = vehicle.driver
        if not driver:
            return JsonResponse({'error': '未找到司机信息'}, status=404)
        else:
            print('yousiji1')
        # 构造需要返回的数据
        event_data = {
            'event': {
                'roadname':roadname,
                'title': event.title,
                'level': event.level,
                'desc': event.desc,
                'carno': event.carno,
                'event_time': event.event_time.strftime('%Y-%m-%d %H:%M:%S'),
            },
            'driver': {
                'name': driver.name,
                'phone': driver.phone,
                'driver_license': driver.license_number,
            }
        }
        return JsonResponse(event_data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)























def get_case_trend_data(request):
    # 查询数据库中的数据
    #car_trends = CarTrend.objects.all()
    road_id=request.GET.get('road')
    start_time = request.GET.get('startTime','2025-04-01') # 获取起始时间
    end_time =request.GET.get('endTime','2025-04-02')
    car_trends = Road_Vehicle.objects.filter(road__id=road_id,date__gte=start_time, date__lte=end_time)

    # 提取日期和对应的值
    days = [trend.date for trend in car_trends]
    values = [trend.traffic_flow for trend in car_trends]

    # 返回 JSON 格式的数据
    return JsonResponse({'days': days, 'values': values})

def get_vehicle_data(request):
    # 查询的时间范围
   #start_date = '2025-04-01'
    #end_date = '2025-04-05'
    road_id = request.GET.get('road')
    start_date = request.GET.get('startTime', '2025-04-01')  # 获取起始时间
    end_date = request.GET.get('endTime','2025-04-02')

    # 获取指定日期范围的记录
    vehicle_data = Road_Vehicle.objects.filter(road__id = road_id,date__range=[start_date, end_date])

    # 按日期聚合每种车辆类型的数量
    aggregated_data = vehicle_data.values('date').annotate(
        car_sum=Sum('car'),
        bus_sum=Sum('bus'),
        van_sum=Sum('van'),
        truck_sum=Sum('truck'),
        danger_sum=Sum('dangerous')
    ).order_by('date')

    # 构建结果结构
    result = {
        'dates': [],
        'car': [],
        'bus': [],
        'van': [],
        'truck': [],
        'dangers': []
    }

    for record in aggregated_data:
        result['dates'].append(record['date'])
        result['car'].append(record['car_sum'] or 0)
        result['bus'].append(record['bus_sum'] or 0)
        result['van'].append(record['van_sum'] or 0)
        result['truck'].append(record['truck_sum'] or 0)
        result['dangers'].append(record['danger_sum'] or 0)

    return JsonResponse(result)
def get_congestion_data(request):
    # 获取过去一周的拥堵数据（可根据需求修改范围）
    # start_date = '2025-04-01'
    # end_date = '2025-04-07'
    road_id = request.GET.get('road')
    start_date = request.GET.get('startTime')  # 获取起始时间
    end_date = request.GET.get('endTime' )

    # 查询时间段内的拥堵度平均值
    data = Road_Vehicle.objects.filter(road_id=road_id,date__range=[start_date, end_date]) \
        .values('date') \
        .annotate(avg_congestion=Avg('congestion')) \
        .order_by('date')

    result = {
        'dates': [],
        'congestion': []
    }

    for item in data:
        result['dates'].append(item['date'].strftime('%Y-%m-%d'))  # 格式化日期
        result['congestion'].append(round(item['avg_congestion'], 2))  # 拥堵度取两位小数

    return JsonResponse(result)


def get_event_stats(request):
    # start_date = '2025-04-01'
    # end_date = '2025-04-07'
    road_id = request.GET.get('road')
    start_date = request.GET.get('startTime')  # 获取起始时间
    end_date = request.GET.get('endTime')

    # start_datetime = datetime.strptime(start_date, '%Y-%m-%d')
    # end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
    # start_datetime = datetime.combine(start_datetime.date(), datetime.min.time())  # 设置时间为 00:00:00
    # end_datetime = datetime.combine(end_datetime.date(), datetime.max.time())  # 设置时间为 23:59:59

    # 安全处理：默认范围为空时返回全量
    res = Event.objects.filter(road_id=road_id, event_time__range=[start_date, end_date])
    
    level_counts = {
        "一级事故": res.filter(level='一级').count(),
        "二级事故": res.filter(level='二级').count(),
        "三级事故": res.filter(level='三级').count(),
    }
    total = sum(level_counts.values())
    return JsonResponse({
        "total": total,
        "start": "start_date",
        "end": " end_date",
        "data": [
            {"name": "一级事故", "value": level_counts["一级事故"]},
            {"name": "二级事故", "value": level_counts["二级事故"]},
            {"name": "三级事故", "value": level_counts["三级事故"]},
        ]
    })













# =================================================================
def cv2ImgAddText(img, text, left, top, textColor=(0, 255, 0), textSize=20):
    if (isinstance(img, np.ndarray)):  # 判断是否OpenCV图片类型
        img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)
    fontText = ImageFont.truetype(
        "car_plate/platech.ttf", textSize, encoding="utf-8")
    draw.text((left, top), text, textColor, font=fontText)
    return cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)


def get_split_merge(img):
    h, w, c = img.shape
    img_upper = img[0:int(5 / 12 * h), :]
    img_lower = img[int(1 / 3 * h):, :]
    img_upper = cv2.resize(img_upper, (img_lower.shape[1], img_lower.shape[0]))
    new_img = np.hstack((img_upper, img_lower))
    return new_img


class myNet_ocr(nn.Module):
    def __init__(self, cfg=None, num_classes=78, export=False):
        super(myNet_ocr, self).__init__()
        if cfg is None:
            cfg = [32, 32, 64, 64, 'M', 128, 128, 'M', 196, 196, 'M', 256, 256]
            # cfg =[32,32,'M',64,64,'M',128,128,'M',256,256]
        self.feature = self.make_layers(cfg, True)
        self.export = export
        # self.classifier = nn.Linear(cfg[-1], num_classes)
        # self.loc =  nn.MaxPool2d((2, 2), (5, 1), (0, 1),ceil_mode=True)
        # self.loc =  nn.AvgPool2d((2, 2), (5, 2), (0, 1),ceil_mode=False)
        self.loc = nn.MaxPool2d((5, 2), (1, 1), (0, 1), ceil_mode=False)
        self.newCnn = nn.Conv2d(cfg[-1], num_classes, 1, 1)
        # self.newBn=nn.BatchNorm2d(num_classes)

    def make_layers(self, cfg, batch_norm=False):
        layers = []
        in_channels = 3
        for i in range(len(cfg)):
            if i == 0:
                conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=5, stride=1)
                if batch_norm:
                    layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                else:
                    layers += [conv2d, nn.ReLU(inplace=True)]
                in_channels = cfg[i]
            else:
                if cfg[i] == 'M':
                    layers += [nn.MaxPool2d(kernel_size=3, stride=2, ceil_mode=True)]
                else:
                    conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=3, padding=(1, 1), stride=1)
                    if batch_norm:
                        layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                    else:
                        layers += [conv2d, nn.ReLU(inplace=True)]
                    in_channels = cfg[i]
        return nn.Sequential(*layers)

    def forward(self, x):
        x = self.feature(x)
        x = self.loc(x)
        x = self.newCnn(x)
        # x=self.newBn(x)
        if self.export:
            conv = x.squeeze(2)  # b *512 * width
            conv = conv.transpose(2, 1)  # [w, b, c]
            # conv =conv.argmax(dim=2)
            return conv
        else:
            b, c, h, w = x.size()
            assert h == 1, "the height of conv must be 1"
            conv = x.squeeze(2)  # b *512 * width
            conv = conv.permute(2, 0, 1)  # [w, b, c]
            # output = F.log_softmax(self.rnn(conv), dim=2)
            output = torch.softmax(conv, dim=2)
            return output


myCfg = [32, 'M', 64, 'M', 96, 'M', 128, 'M', 256]


class myNet(nn.Module):
    def __init__(self, cfg=None, num_classes=3):
        super(myNet, self).__init__()
        if cfg is None:
            cfg = myCfg
        self.feature = self.make_layers(cfg, True)
        self.classifier = nn.Linear(cfg[-1], num_classes)

    def make_layers(self, cfg, batch_norm=False):
        layers = []
        in_channels = 3
        for i in range(len(cfg)):
            if i == 0:
                conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=5, stride=1)
                if batch_norm:
                    layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                else:
                    layers += [conv2d, nn.ReLU(inplace=True)]
                in_channels = cfg[i]
            else:
                if cfg[i] == 'M':
                    layers += [nn.MaxPool2d(kernel_size=3, stride=2, ceil_mode=True)]
                else:
                    conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=3, padding=1, stride=1)
                    if batch_norm:
                        layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                    else:
                        layers += [conv2d, nn.ReLU(inplace=True)]
                    in_channels = cfg[i]
        return nn.Sequential(*layers)

    def forward(self, x):
        x = self.feature(x)
        x = nn.AvgPool2d(kernel_size=3, stride=1)(x)
        x = x.view(x.size(0), -1)
        y = self.classifier(x)
        return y


class MyNet_color(nn.Module):
    def __init__(self, class_num=6):
        super(MyNet_color, self).__init__()
        self.class_num = class_num
        self.backbone = nn.Sequential(
            nn.Conv2d(in_channels=3, out_channels=16, kernel_size=(5, 5), stride=(1, 1)),  # 0
            torch.nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=(2, 2)),
            nn.Dropout(0),
            nn.Flatten(),
            nn.Linear(480, 64),
            nn.Dropout(0),
            nn.ReLU(),
            nn.Linear(64, class_num),
            nn.Dropout(0),
            nn.Softmax(1)
        )

    def forward(self, x):
        logits = self.backbone(x)

        return logits


class myNet_ocr_color(nn.Module):
    def __init__(self, cfg=None, num_classes=78, export=False, color_num=None):
        super(myNet_ocr_color, self).__init__()
        if cfg is None:
            cfg = [32, 32, 64, 64, 'M', 128, 128, 'M', 196, 196, 'M', 256, 256]
            # cfg =[32,32,'M',64,64,'M',128,128,'M',256,256]
        self.feature = self.make_layers(cfg, True)
        self.export = export
        self.color_num = color_num
        self.conv_out_num = 12  # 颜色第一个卷积层输出通道12
        if self.color_num:
            self.conv1 = nn.Conv2d(cfg[-1], self.conv_out_num, kernel_size=3, stride=2)
            self.bn1 = nn.BatchNorm2d(self.conv_out_num)
            self.relu1 = nn.ReLU(inplace=True)
            self.gap = nn.AdaptiveAvgPool2d(output_size=1)
            self.color_classifier = nn.Conv2d(self.conv_out_num, self.color_num, kernel_size=1, stride=1)
            self.color_bn = nn.BatchNorm2d(self.color_num)
            self.flatten = nn.Flatten()
        self.loc = nn.MaxPool2d((5, 2), (1, 1), (0, 1), ceil_mode=False)
        self.newCnn = nn.Conv2d(cfg[-1], num_classes, 1, 1)
        # self.newBn=nn.BatchNorm2d(num_classes)

    def make_layers(self, cfg, batch_norm=False):
        layers = []
        in_channels = 3
        for i in range(len(cfg)):
            if i == 0:
                conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=5, stride=1)
                if batch_norm:
                    layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                else:
                    layers += [conv2d, nn.ReLU(inplace=True)]
                in_channels = cfg[i]
            else:
                if cfg[i] == 'M':
                    layers += [nn.MaxPool2d(kernel_size=3, stride=2, ceil_mode=True)]
                else:
                    conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=3, padding=(1, 1), stride=1)
                    if batch_norm:
                        layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                    else:
                        layers += [conv2d, nn.ReLU(inplace=True)]
                    in_channels = cfg[i]
        return nn.Sequential(*layers)

    def forward(self, x):
        x = self.feature(x)
        if self.color_num:
            x_color = self.conv1(x)
            x_color = self.bn1(x_color)
            x_color = self.relu1(x_color)
            x_color = self.color_classifier(x_color)
            x_color = self.color_bn(x_color)
            x_color = self.gap(x_color)
            x_color = self.flatten(x_color)
        x = self.loc(x)
        x = self.newCnn(x)

        if self.export:
            conv = x.squeeze(2)  # b *512 * width
            conv = conv.transpose(2, 1)  # [w, b, c]
            if self.color_num:
                return conv, x_color
            return conv
        # else:
        #     b, c, h, w = x.size()
        #     assert h == 1, "the height of conv must be 1"
        #     conv = x.squeeze(2)  # b *512 * width
        #     conv = conv.permute(2, 0, 1)  # [w, b, c]
        #     output = F.log_softmax(conv, dim=2)
        #     if self.color_num:
        #         return output, x_color
        #     return output


def cv_imread(path):  # 可以读取中文路径的图片
    img = cv2.imdecode(np.fromfile(path, dtype=np.uint8), -1)
    return img


def allFilePath(rootPath, allFIleList):
    fileList = os.listdir(rootPath)
    for temp in fileList:
        if os.path.isfile(os.path.join(rootPath, temp)):
            if temp.endswith('.jpg') or temp.endswith('.png') or temp.endswith('.JPG'):
                allFIleList.append(os.path.join(rootPath, temp))
        else:
            allFilePath(os.path.join(rootPath, temp), allFIleList)


device = torch.device('cuda') if torch.cuda.is_available() else torch.device("cpu")
color = ['黑色', '蓝色', '绿色', '白色', '黄色']
plateName = r"#京沪津渝冀晋蒙辽吉黑苏浙皖闽赣鲁豫鄂湘粤桂琼川贵云藏陕甘青宁新学警港澳挂使领民航危0123456789ABCDEFGHJKLMNPQRSTUVWXYZ险品"
mean_value, std_value = (0.588, 0.193)


def decodePlate(preds):
    pre = 0
    newPreds = []
    index = []
    for i in range(len(preds)):
        if preds[i] != 0 and preds[i] != pre:
            newPreds.append(preds[i])
            index.append(i)
        pre = preds[i]
    return newPreds, index


def image_processing(img, device):
    img = cv2.resize(img, (168, 48))
    img = np.reshape(img, (48, 168, 3))

    # normalize
    img = img.astype(np.float32)
    img = (img / 255. - mean_value) / std_value
    img = img.transpose([2, 0, 1])
    img = torch.from_numpy(img)

    img = img.to(device)
    img = img.view(1, *img.size())
    return img


def get_plate_result(img, device, model, is_color=False):
    input = image_processing(img, device)
    if is_color:  # 是否识别颜色
        preds, color_preds = model(input)
        color_preds = torch.softmax(color_preds, dim=-1)
        color_conf, color_index = torch.max(color_preds, dim=-1)
        color_conf = color_conf.item()
    else:
        preds = model(input)
    preds = torch.softmax(preds, dim=-1)
    prob, index = preds.max(dim=-1)
    index = index.view(-1).detach().cpu().numpy()
    prob = prob.view(-1).detach().cpu().numpy()

    # preds=preds.view(-1).detach().cpu().numpy()
    newPreds, new_index = decodePlate(index)
    prob = prob[new_index]
    plate = ""
    for i in newPreds:
        plate += plateName[i]
    # if not (plate[0] in plateName[1:44] ):
    #     return ""
    if is_color:
        return plate, prob, color[color_index], color_conf  # 返回车牌号以及每个字符的概率,以及颜色，和颜色的概率
    else:
        return plate, prob


def init_model(device, model_path, is_color=False):
    # print( print(sys.path))
    # model_path ="plate_recognition/model/checkpoint_61_acc_0.9715.pth"
    check_point = torch.load(model_path, map_location=device)
    model_state = check_point['state_dict']
    cfg = check_point['cfg']
    color_classes = 0
    if is_color:
        color_classes = 5  # 颜色类别数
    model = myNet_ocr_color(num_classes=len(plateName), export=True, cfg=cfg, color_num=color_classes)

    model.load_state_dict(model_state, strict=False)
    model.to(device)
    model.eval()
    return model


def allFilePath(rootPath, allFIleList):  # 读取文件夹内的文件，放到list
    fileList = os.listdir(rootPath)
    for temp in fileList:
        if os.path.isfile(os.path.join(rootPath, temp)):
            allFIleList.append(os.path.join(rootPath, temp))
        else:
            allFilePath(os.path.join(rootPath, temp), allFIleList)


def four_point_transform(image, pts):  # 透视变换得到车牌小图
    # rect = order_points(pts)
    rect = pts.astype('float32')
    (tl, tr, br, bl) = rect
    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    maxWidth = max(int(widthA), int(widthB))
    heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    maxHeight = max(int(heightA), int(heightB))
    dst = np.array([
        [0, 0],
        [maxWidth - 1, 0],
        [maxWidth - 1, maxHeight - 1],
        [0, maxHeight - 1]], dtype="float32")
    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
    return warped


def letter_box(img, size=(640, 640)):  # yolo 前处理 letter_box操作
    h, w, _ = img.shape
    r = min(size[0] / h, size[1] / w)
    new_h, new_w = int(h * r), int(w * r)
    new_img = cv2.resize(img, (new_w, new_h))
    left = int((size[1] - new_w) / 2)
    top = int((size[0] - new_h) / 2)
    right = size[1] - left - new_w
    bottom = size[0] - top - new_h
    img = cv2.copyMakeBorder(new_img, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
    return img, r, left, top


def load_model(weights, device):  # 加载yolov8 模型
    model = attempt_load_weights(weights, device=device)  # load FP32 model
    return model


def xywh2xyxy(det):  # xywh转化为xyxy
    y = det.clone()
    y[:, 0] = det[:, 0] - det[0:, 2] / 2
    y[:, 1] = det[:, 1] - det[0:, 3] / 2
    y[:, 2] = det[:, 0] + det[0:, 2] / 2
    y[:, 3] = det[:, 1] + det[0:, 3] / 2
    return y


def my_nums(dets, iou_thresh):  # nms操作
    y = dets.clone()
    y_box_score = y[:, :5]
    index = torch.argsort(y_box_score[:, -1], descending=True)
    keep = []
    while index.size()[0] > 0:
        i = index[0].item()
        keep.append(i)
        x1 = torch.maximum(y_box_score[i, 0], y_box_score[index[1:], 0])
        y1 = torch.maximum(y_box_score[i, 1], y_box_score[index[1:], 1])
        x2 = torch.minimum(y_box_score[i, 2], y_box_score[index[1:], 2])
        y2 = torch.minimum(y_box_score[i, 3], y_box_score[index[1:], 3])
        zero_ = torch.tensor(0).to(device)
        w = torch.maximum(zero_, x2 - x1)
        h = torch.maximum(zero_, y2 - y1)
        inter_area = w * h
        nuion_area1 = (y_box_score[i, 2] - y_box_score[i, 0]) * (y_box_score[i, 3] - y_box_score[i, 1])  # 计算交集
        union_area2 = (y_box_score[index[1:], 2] - y_box_score[index[1:], 0]) * (
                    y_box_score[index[1:], 3] - y_box_score[index[1:], 1])  # 计算并集

        iou = inter_area / (nuion_area1 + union_area2 - inter_area)  # 计算iou

        idx = torch.where(iou <= iou_thresh)[0]  # 保留iou小于iou_thresh的
        index = index[idx + 1]
    return keep


def restore_box(dets, r, left, top):  # 坐标还原到原图上

    dets[:, [0, 2]] = dets[:, [0, 2]] - left
    dets[:, [1, 3]] = dets[:, [1, 3]] - top
    dets[:, :4] /= r
    # dets[:,5:13]/=r

    return dets
    # pass


def post_processing(prediction, conf, iou_thresh, r, left, top):  # 后处理

    prediction = prediction.permute(0, 2, 1).squeeze(0)
    xc = prediction[:, 4:6].amax(1) > conf  # 过滤掉小于conf的框
    x = prediction[xc]
    if not len(x):
        return []
    boxes = x[:, :4]  # 框
    boxes = xywh2xyxy(boxes)  # 中心点 宽高 变为 左上 右下两个点
    score, index = torch.max(x[:, 4:6], dim=-1, keepdim=True)  # 找出得分和所属类别
    x = torch.cat((boxes, score, x[:, 6:14], index), dim=1)  # 重新组合

    score = x[:, 4]
    keep = my_nums(x, iou_thresh)
    x = x[keep]
    x = restore_box(x, r, left, top)
    return x


def pre_processing(img, opt, device):  # 前处理
    img, r, left, top = letter_box(img, (opt.img_size, opt.img_size))
    # print(img.shape)
    img = img[:, :, ::-1].transpose((2, 0, 1)).copy()  # bgr2rgb hwc2chw
    img = torch.from_numpy(img).to(device)
    img = img.float()
    img = img / 255.0
    img = img.unsqueeze(0)
    return img, r, left, top


def det_rec_plate(opt,img, img_ori, detect_model, plate_rec_model, use_tracking=False, track_id=None):
    result_list = []
    img, r, left, top = pre_processing(img, opt, device)  # 前处理

    # 根据是否使用跟踪功能选择不同的处理方式
    if use_tracking and isinstance(detect_model, YOLO):
        # 使用跟踪功能时，直接使用原始图像进行推理
        results = detect_model.track(img_ori, persist=True, verbose=False)
        if results[0].boxes is not None and len(results[0].boxes) > 0:
            boxes = results[0].boxes.cpu().numpy()
            for i, box in enumerate(boxes):
                result_dict = {}
                # 获取边界框坐标
                rect = box.xyxy[0].astype(int).tolist()

                # 添加边界检查
                if rect[0] >= img_ori.shape[1] or rect[2] <= 0 or rect[1] >= img_ori.shape[0] or rect[3] <= 0:
                    continue

                # 确保坐标在有效范围内
                rect[0] = max(0, rect[0])
                rect[1] = max(0, rect[1])
                rect[2] = min(img_ori.shape[1], rect[2])
                rect[3] = min(img_ori.shape[0], rect[3])

                # 检查ROI区域是否有效
                if rect[2] <= rect[0] or rect[3] <= rect[1]:
                    continue

                # 获取类别和置信度
                label = int(box.cls[0])
                conf = box.conf[0]

                # 获取跟踪ID（如果有）
                track_id = None
                if hasattr(box, 'id') and box.id is not None:
                    track_id = int(box.id[0])

                # 提取车牌ROI
                roi_img = img_ori[rect[1]:rect[3], rect[0]:rect[2]]

                # 检查ROI是否为空
                if roi_img is None or roi_img.size == 0:
                    continue

                if int(label):
                    roi_img = get_split_merge(roi_img)

                # 识别车牌
                plate_number, rec_prob, plate_color, color_conf = get_plate_result(roi_img, device, plate_rec_model,
                                                                                   is_color=True)

                # 构建结果字典
                result_dict['plate_no'] = plate_number  # 车牌号
                result_dict['plate_color'] = plate_color  # 车牌颜色
                result_dict['rect'] = rect  # 车牌roi区域
                result_dict['detect_conf'] = float(conf)  # 检测区域得分
                result_dict['roi_height'] = roi_img.shape[0]  # 车牌高度
                result_dict['color_conf'] = color_conf  # 颜色得分
                result_dict['plate_type'] = int(label)  # 单双层 0单层 1双层
                if track_id is not None:
                    result_dict['track_id'] = track_id  # 跟踪ID
                result_list.append(result_dict)
    else:
        # 使用原始检测方式
        predict = detect_model(img)[0]
        outputs = post_processing(predict, 0.3, 0.5, r, left, top)  # 后处理
        for output in outputs:
            result_dict = {}
            output = output.squeeze().cpu().numpy().tolist()
            rect = output[:4]
            rect = [int(x) for x in rect]

            # 添加边界检查
            if rect[0] >= img_ori.shape[1] or rect[2] <= 0 or rect[1] >= img_ori.shape[0] or rect[3] <= 0:
                continue

            # 确保坐标在有效范围内
            rect[0] = max(0, rect[0])
            rect[1] = max(0, rect[1])
            rect[2] = min(img_ori.shape[1], rect[2])
            rect[3] = min(img_ori.shape[0], rect[3])

            # 检查ROI区域是否有效
            if rect[2] <= rect[0] or rect[3] <= rect[1]:
                continue

            label = output[-1]
            roi_img = img_ori[rect[1]:rect[3], rect[0]:rect[2]]

            # 检查ROI是否为空
            if roi_img is None or roi_img.size == 0:
                continue

            if int(label):
                roi_img = get_split_merge(roi_img)

            # 识别车牌
            plate_number, rec_prob, plate_color, color_conf = get_plate_result(roi_img, device, plate_rec_model,
                                                                               is_color=True)

            # 构建结果字典
            result_dict['plate_no'] = plate_number  # 车牌号
            result_dict['plate_color'] = plate_color  # 车牌颜色
            result_dict['rect'] = rect  # 车牌roi区域
            result_dict['detect_conf'] = output[4]  # 检测区域得分
            result_dict['roi_height'] = roi_img.shape[0]  # 车牌高度
            result_dict['color_conf'] = color_conf  # 颜色得分
            result_dict['plate_type'] = int(label)  # 单双层 0单层 1双层
            if track_id is not None:
                result_dict['track_id'] = track_id  # 跟踪ID
            result_list.append(result_dict)


    return result_list


def draw_result(orgimg, dict_list, is_color=False):  # 车牌结果画出来
    result_str = ""
    for result in dict_list:
        rect_area = result['rect']

        x, y, w, h = rect_area[0], rect_area[1], rect_area[2] - rect_area[0], rect_area[3] - rect_area[1]
        padding_w = 0.05 * w
        padding_h = 0.11 * h
        rect_area[0] = max(0, int(x - padding_w))
        rect_area[1] = max(0, int(y - padding_h))
        rect_area[2] = min(orgimg.shape[1], int(rect_area[2] + padding_w))
        rect_area[3] = min(orgimg.shape[0], int(rect_area[3] + padding_h))

        height_area = result['roi_height']
        # landmarks=result['landmarks']
        result_p = result['plate_no']
        if result['plate_type'] == 0:  # 单层
            result_p += " " + result['plate_color']
        else:  # 双层
            result_p += " " + result['plate_color'] + "双层"

        # 如果有跟踪ID，添加到显示文本中
        if 'track_id' in result:
            result_p += f" ID:{result['track_id']}"

        result_str += result_p + " "
        # for i in range(4):  #关键点
        #     cv2.circle(orgimg, (int(landmarks[i][0]), int(landmarks[i][1])), 5, clors[i], -1)

        # 根据是否有跟踪ID选择不同的颜色
        box_color = (0, 255, 0) if 'track_id' in result else (0, 0, 255)  # 有跟踪ID用绿色，否则用红色
        cv2.rectangle(orgimg, (rect_area[0], rect_area[1]), (rect_area[2], rect_area[3]), box_color, 2)  # 画框

        labelSize = cv2.getTextSize(result_p, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)  # 获得字体的大小
        if rect_area[0] + labelSize[0][0] > orgimg.shape[1]:  # 防止显示的文字越界
            rect_area[0] = int(orgimg.shape[1] - labelSize[0][0])
        orgimg = cv2.rectangle(orgimg, (rect_area[0], int(rect_area[1] - round(1.6 * labelSize[0][1]))),
                               (int(rect_area[0] + round(1.2 * labelSize[0][0])), rect_area[1] + labelSize[1]),
                               (255, 255, 255), cv2.FILLED)  # 画文字框,背景白色

        if len(result) >= 6:
            orgimg = cv2ImgAddText(orgimg, result_p, rect_area[0], int(rect_area[1] - round(1.6 * labelSize[0][1])),
                                   (0, 0, 0), 21)
            # orgimg=cv2ImgAddText(orgimg,result_p,rect_area[0]-height_area,rect_area[1]-height_area-10,(0,255,0),height_area)

    # print(result_str)
    return orgimg


def process_video(video_path, detect_model, plate_rec_model, save_path, opt):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("Error: Could not open video.")
        return

    frame_count = 0
    time_all = 0
    use_tracking = isinstance(detect_model, YOLO)

    # 创建字典来跟踪每个ID出现的次数
    id_counter = {}

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        time_b = time.time()
        img_ori = copy.deepcopy(frame)
        result_list = det_rec_plate(opt,frame, img_ori, detect_model, plate_rec_model, use_tracking=use_tracking)

        # 初始化打印用的变量，避免未赋值错误
        plate3 = "未识别"
        id3 = "无"

        # 处理检测结果，跟踪ID出现次数
        for result in result_list:
            if 'track_id' in result and 'plate_no' in result:
                track_id = result['track_id']
                plate_no = result['plate_no']

                # 更新ID计数
                if track_id not in id_counter:
                    id_counter[track_id] = 1
                else:
                    id_counter[track_id] += 1

                # 当ID第三次出现时打印信息
                if id_counter[track_id] == 3:
                    plate3 = plate_no
                    id3 = track_id
                    # print(f"车牌号: {plate_no}, ID: {track_id}")

        processed_frame = draw_result(frame, result_list)
        time_e = time.time()
        time_gap = time_e - time_b
        time_all += time_gap

        if plate3 != "未识别":
            entry_time = timezone.now()
            existing_record = entry_Vehicle.objects.filter(carno=plate_no, entry_time=entry_time)
            if not existing_record.exists():
                print(plate3)
                try:
                    vehicle = Vehicle.objects.select_related('driver').get(carno=plate3.strip())
                    company = vehicle.company
                    category = vehicle.category
                except Vehicle.DoesNotExist:
                    # 如果车辆记录不存在，则设置为未知
                    company = "未知"
                    category = "未知"
                entry_Vehicle.objects.create(
                    carno=plate3,
                    company=company,
                    category=category,
                    entry_time=entry_time  # 存储当前日期时间
                )
            print(f"车牌号: {plate3}, ID: {id3}")

        # 显示处理后的帧，不保存视频
        cv2.imshow("Processed Video", processed_frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        if frame_count % 30 == 0:
            print(f"Processed {frame_count} frames, average time per frame: {time_all / frame_count:.3f}s")

    cap.release()
    cv2.destroyAllWindows()
    print("Video processing completed.")
    print(f"Total frames: {frame_count}, Average time per frame: {time_all / frame_count:.3f}s")


def test():
    # 使用配置类替代argparse
    class Config:
        def __init__(self):
            self.detect_model = r'car_plate/yolov8s.pt'  # yolov8检测模型
            self.rec_model = r'car_plate/plate_rec_color.pth'  # 车牌字符识别模型
            self.image_path = ''  # 待识别图片路径
            self.video_path = 'car_plate/VCG4289598877.mp4'  # 视频路径参数
            self.img_size = 640  # yolov8 网络模型输入大小
            self.output = 'result'  # 结果保存的文件夹
            self.tracking = True  # 跟踪功能开关
            self.tracker = 'botsort.yaml'  # 跟踪器类型


    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    clors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (0, 255, 255)]
    opt = Config()
    save_path = opt.output

    if not os.path.exists(save_path):
        os.mkdir(save_path)

    # 根据是否启用跟踪功能选择不同的模型加载方式
    if opt.tracking:
        # 使用YOLO类加载模型，支持跟踪功能
        print(f"Loading YOLO model with tracking enabled, using {opt.tracker} tracker...")
        detect_model = YOLO(opt.detect_model)
        detect_model.to(device)
    else:
        # 使用原始方式加载模型，不支持跟踪
        detect_model = load_model(opt.detect_model, device)

    plate_rec_model = init_model(device, opt.rec_model, is_color=True)

    # 计算模型参数量
    if not opt.tracking:
        total = sum(p.numel() for p in detect_model.parameters())
        print(f"yolov8 detect params: {total / 1e6:.2f}M")
    total_1 = sum(p.numel() for p in plate_rec_model.parameters())
    print(f"rec params: {total_1 / 1e6:.2f}M")

    if not opt.tracking:
        detect_model.eval()

    # 根据输入类型选择处理方式
    if opt.video_path and os.path.isfile(opt.video_path):
        # 处理视频
        process_video(opt.video_path, detect_model, plate_rec_model, save_path, opt)
    else:
        # 处理图片
        file_list = []
        allFilePath(opt.image_path, file_list)
        count = 0
        time_all = 0
        time_begin = time.time()
        for pic_ in file_list:
            if not pic_.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp')):  # 跳过非图片文件
                continue
            print(count, pic_, end=" ")
            time_b = time.time()
            img = cv2.imread(pic_)
            img_ori = copy.deepcopy(img)
            result_list = det_rec_plate(opt,img, img_ori, detect_model, plate_rec_model)
            time_e = time.time()
            ori_img = draw_result(img, result_list)
            img_name = os.path.basename(pic_)
            save_img_path = os.path.join(save_path, img_name)
            time_gap = time_e - time_b
            if count:
                time_all += time_gap
            count += 1
            cv2.imwrite(save_img_path, ori_img)
        if count > 1:
            print(f"sumTime time is {time.time() - time_begin} s, average pic time is {time_all / (count - 1)}")
import heapq
import math
def get_internal_path(request):
    start_lng = request.GET.get('start_lng')
    start_lat = request.GET.get('start_lat')
    end_lng = request.GET.get('end_lng')
    end_lat = request.GET.get('end_lat')

    roads = Road.objects.all()
    graph = {}

    # Haversine公式计算两点之间的距离（单位：米）
    def haversine(lon1, lat1, lon2, lat2):
        R = 6371  # 地球半径（千米）
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = math.sin(delta_phi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return R * c * 1000  # 返回米

    # 建图
    for road in roads:
        start = (float(road.startPoint_lng), float(road.startPoint_lat))
        end = (float(road.endPoint_lng), float(road.endPoint_lat))
        # 使用Haversine公式计算两个点之间的距离
        distance = haversine(start[0], start[1], end[0], end[1])
        congestion_factor = 1 + road.congestion * 1  # 考虑拥堵因子
        weight = distance * congestion_factor  # 权重为实际距离乘以拥堵因子

        graph.setdefault(start, []).append((end, weight))
        graph.setdefault(end, []).append((start, weight))  # 如果是双向道路

    # ✅ 找最近的图中节点（吸附起点和终点）
    def find_nearest_node(point, nodes):
        min_dist = float('inf')
        nearest = None
        for node in nodes:
            dist = ((point[0] - node[0]) ** 2 + (point[1] - node[1]) ** 2) ** 0.5
            if dist < min_dist:
                min_dist = dist
                nearest = node
        return nearest

    nodes = list(graph.keys())

    start_point = find_nearest_node((float(start_lng), float(start_lat)), nodes)
    end_point = find_nearest_node((float(end_lng), float(end_lat)), nodes)

    # Dijkstra 最短路径
    def dijkstra(start, end):
        queue = [(0, start, [])]
        seen = set()
        while queue:
            cost, node, path = heapq.heappop(queue)
            if node in seen:
                continue
            seen.add(node)
            path = path + [node]
            if node == end:
                return path
            for neighbor, w in graph.get(node, []):
                if neighbor not in seen:
                    heapq.heappush(queue, (cost + w, neighbor, path))
        return []

    path = dijkstra(start_point, end_point)

    return JsonResponse({
        "path": [{"lng": p[0], "lat": p[1]} for p in path]
    })