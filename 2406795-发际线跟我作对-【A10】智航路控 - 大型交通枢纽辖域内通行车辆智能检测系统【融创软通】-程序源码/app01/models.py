from django.db import models
from django.utils import timezone
# Create your models here.
from django.db import models
from django.utils import timezone
VEHICLE_TYPES = [
    ('car', '小汽车'),
    ('bus', '客车'),
    ('truck', '卡车'),
    ('dangerous', '危险品运输车'),
]
class User(models.Model):
    name = models.CharField(max_length=30)
    password = models.CharField(max_length=200)
    email = models.EmailField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

class entry_Vehicle(models.Model):
    carno = models.CharField(max_length=20, verbose_name="车牌号")
    company = models.CharField(max_length=100, verbose_name="所属企业")
    category = models.CharField(max_length=50, verbose_name="车辆类型")
    entry_time = models.DateTimeField()
class Entrance(models.Model):
    name = models.CharField(max_length=100)
    lng = models.CharField(max_length=255)
    lat = models.CharField(max_length=255)
    desc = models.CharField(max_length=255, default='无描述')  # 设置默认值
class End(models.Model):
    name = models.CharField(max_length=100)
    lng = models.CharField(max_length=255)
    lat = models.CharField(max_length=255)
    desc = models.CharField(max_length=255, default='无描述')

class Road(models.Model):
    name = models.CharField(max_length=100)
    length = models.FloatField()  # 单位：米
    desc = models.CharField(max_length=255, default='无描述')
    startPoint_lng = models.CharField(max_length=100)
    startPoint_lat = models.CharField(max_length=100)
    endPoint_lng = models.CharField(max_length=100)
    endPoint_lat = models.CharField(max_length=100)
    updated_at = models.DateTimeField(auto_now=True)
    congestion = models.IntegerField(default=1)  # 拥堵情况：0-4

    def __str__(self):
        return self.name

class Video(models.Model):
    title = models.CharField(max_length=255, help_text="视频标题")
    cameraid = models.IntegerField()
    file_name = models.CharField(max_length=255, help_text="MinIO 中存储的文件名称")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_url = models.CharField(max_length=500)

    def __str__(self):
        return self.title

class Camera(models.Model):
    road = models.ForeignKey(Road, related_name='cameras', on_delete=models.CASCADE, default=1)  # 设置默认的外键
    cameraName = models.CharField(max_length=255, default='第一个')
    lng=models.CharField(max_length=255)
    lat=models.CharField(max_length=255)
    filename=models.CharField(max_length=255)
    desc = models.CharField(max_length=255, default='无描述')  # 设置默认值
    def __str__(self):
        return f"Camera {self.id} - {self.cameraName}"

class OptimalRoute(models.Model):
    vehicle = models.ForeignKey('Vehicle', on_delete=models.CASCADE, verbose_name="车辆")  # 将司机替换为车辆
    start_point_lng = models.CharField(max_length=100)  # 起点经度
    start_point_lat = models.CharField(max_length=100)  # 起点纬度
    end_point_lng = models.CharField(max_length=100)  # 终点经度
    end_point_lat = models.CharField(max_length=100)  # 终点纬度
    roads = models.ManyToManyField('Road', related_name='optimal_routes')  # 最优路径经过的道路
    total_length = models.FloatField()  # 路径总长度
    created_at = models.DateTimeField(auto_now_add=True)  # 创建时间
    updated_at = models.DateTimeField(auto_now=True)  # 最后更新时间
    destination = models.CharField(max_length=100, default='未知', verbose_name="终点名称")
    startname = models.CharField(max_length=100, default='未知', verbose_name="起点名称")

    def __str__(self):
        return f"Optimal Route for Vehicle {self.vehicle.carno} from {self.start_point_lng}, {self.start_point_lat} to {self.end_point_lng}, {self.end_point_lat}"
class Appointment(models.Model):
    optimal_route = models.ForeignKey('OptimalRoute', on_delete=models.CASCADE, verbose_name="最优路径")  # 预约的最优路径
    time = models.DateTimeField(verbose_name="预约时间")  # 预约时间

    def __str__(self):
        return f"Appointment for Route {self.optimal_route.id} at {self.time}"

    def __str__(self):
        return f"Appointment for Vehicle {self.vehicle.carno} to {self.destination} at {self.time}"
class Road_Vehicle(models.Model):
    road = models.ForeignKey(Road, on_delete=models.CASCADE, related_name='vehicle_statistics')
    congestion = models.IntegerField()  # 拥堵情况：0-100
    traffic_flow = models.IntegerField(default=0)  # 车流量
    car = models.IntegerField(default=0)
    bus = models.IntegerField(default=0)
    van = models.IntegerField(default=0)
    truck = models.IntegerField(default=0)
    dangerous = models.IntegerField(default=0)
    count = models.IntegerField(default=0)  # 所有车辆数量
    date = models.DateField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # 在保存时自动计算所有车辆的数量
        self.count = self.car + self.bus + self.van + self.truck + self.dangerous
        super().save(*args, **kwargs)


class Event(models.Model):
    LEVEL_CHOICES = [
        ('一级', '一级'),
        ('二级', '二级'),
        ('三级', '三级'),
    ]
    title = models.CharField(max_length=255, verbose_name="事件标题")
    road = models.ForeignKey(Road, on_delete=models.CASCADE, related_name="events", verbose_name="所在道路")
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, verbose_name="事件等级")
    desc = models.TextField(verbose_name="事件描述")
    carno = models.CharField(max_length=20, verbose_name="车牌号")
    event_time = models.DateTimeField(auto_now_add=True, verbose_name="事件发生时间")

    def __str__(self):
        return f"{self.title} - {self.level}"
class Driver(models.Model):
    name = models.CharField(max_length=100, verbose_name="司机姓名")
    phone = models.CharField(max_length=15, verbose_name="司机电话")
    email = models.EmailField(max_length=255, unique=True, verbose_name="司机邮箱")
    address = models.CharField(max_length=255, verbose_name="司机地址")
    date_of_birth = models.DateField(verbose_name="出生日期")
    license_number = models.CharField(max_length=50, verbose_name="驾驶证号码")
    registration_time = models.DateTimeField(auto_now_add=True, verbose_name="注册时间")  # 注册时间字段
    last_updated = models.DateTimeField(auto_now=True, verbose_name="最后更新时间")  # 自动更新时间字段

    def __str__(self):
        return self.name

class Vehicle(models.Model):
    carno = models.CharField(max_length=20, unique=True, verbose_name="车牌号")
    driver = models.ForeignKey('Driver', on_delete=models.CASCADE, verbose_name="司机")  # 外键关联到司机
    company = models.CharField(max_length=100, verbose_name="所属企业",default='个人')
    category = models.CharField(max_length=50, verbose_name="车辆类型")
    registration_time = models.DateTimeField(auto_now_add=True, verbose_name="注册时间")  # 注册时间字段
    last_updated = models.DateTimeField(auto_now=True, verbose_name="最后更新时间")  # 自动更新时间字段

    def __str__(self):
        return self.carno
