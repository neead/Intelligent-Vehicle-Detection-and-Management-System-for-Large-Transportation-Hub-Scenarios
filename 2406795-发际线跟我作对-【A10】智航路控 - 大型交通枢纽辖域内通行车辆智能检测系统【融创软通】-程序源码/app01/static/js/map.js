document.addEventListener("DOMContentLoaded", function () {
    const map = document.getElementById("map");
    const saveDataBtn = document.getElementById("saveDataBtn");

    let entryPoints = [];  // 存储入口信息
    let roads = [];        // 存储道路信息
    let selectedPoints = []; // 选中的入口，用于连接道路

    // 生成唯一 ID
    function generateID() {
        return "E" + new Date().getTime();
    }

    // 监听地图点击事件，创建入口
    map.addEventListener("click", function (event) {
        let rect = map.getBoundingClientRect();
        let x = event.clientX - rect.left;
        let y = event.clientY - rect.top;

        let entryID = generateID();
        let entry = { id: entryID, x, y };
        entryPoints.push(entry);

        // 创建可视化的入口点
        let point = document.createElement("div");
        point.className = "entry-point";
        point.style.left = `${x}px`;
        point.style.top = `${y}px`;
        point.dataset.id = entryID;
        map.appendChild(point);

        console.log(`📍 入口创建: ID=${entryID}, X=${x}, Y=${y}`);
    });

    // 监听入口点击事件，创建道路
    map.addEventListener("click", function (event) {
        if (event.target.classList.contains("entry-point")) {
            let entryID = event.target.dataset.id;
            let entry = entryPoints.find(e => e.id === entryID);

            if (entry) {
                selectedPoints.push(entry);

                // 选择两个点后创建道路
                if (selectedPoints.length === 2) {
                    let road = {
                        from: selectedPoints[0].id,
                        to: selectedPoints[1].id
                    };
                    roads.push(road);
                    drawRoad(selectedPoints[0], selectedPoints[1]);

                    console.log(`🛤️ 道路创建: ${road.from} -> ${road.to}`);
                    selectedPoints = []; // 清空选择
                }
            }
        }
    });

    // 绘制虚线道路
    function drawRoad(pointA, pointB) {
        let roadLine = document.createElement("div");
        roadLine.className = "road";
        roadLine.style.left = `${Math.min(pointA.x, pointB.x)}px`;
        roadLine.style.top = `${Math.min(pointA.y, pointB.y)}px`;
        roadLine.style.width = `${Math.abs(pointA.x - pointB.x)}px`;
        roadLine.style.height = `${Math.abs(pointA.y - pointB.y)}px`;
        map.appendChild(roadLine);
    }

    // 保存数据（仅打印到控制台）
    saveDataBtn.addEventListener("click", () => {
        console.log("📌 入口信息：", JSON.stringify(entryPoints, null, 2));
        console.log("📌 道路信息：", JSON.stringify(roads, null, 2));
        alert("数据已打印到控制台！");
    });
});
