# CLAUSUS — Apex 真人動作研究 R1

狀態：SOURCE FK PASS / SINGLE-HAND SWORD & RETARGET NOT VALIDATED。不是正式破界者動畫。

## 固定來源（2026-12-10）
- CMU Graphics Lab Motion Capture Database: https://mocap.cs.cmu.edu/ ，subject 02, trial 07 (swordplay), 120 Hz。原始 https://mocap.cs.cmu.edu/subjects/02/02.asf 與 https://mocap.cs.cmu.edu/subjects/02/02_07.amc 在本執行環境無法下載。
- 已保存 2010 MotionBuilder-friendly BVH conversion by Bruce Hahne（GitHub mirror: https://github.com/una-dinosauria/cmu-mocap/blob/master/data/002/02_07.bvh）；來源與本分支 Git blob SHA 均為 e3f1ec0139b3e9b971f74ab6903172a4b32bdb52。轉換說明 https://github.com/una-dinosauria/cmu-mocap/blob/master/READMEFIRST.txt 。轉換版附加第一個 T-pose，本研究排除它；保留實測資料，不視其為人體原始量測。
- 授權：CMU 官方允許研究及商業產品使用，但禁止直接轉售原資料或轉換資料。Bruce 的轉換說明不加額外限制。保留原來源條款，不將第三方資料視為本專案自有授權。Acknowledgment: The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- 第二候選：Ballan & Cortelazzo, Marker-less Motion Capture of Skinned Models in a Four Camera Set-up using Optical Flow and Silhouettes (3DPVT 2008), Sword Swing, https://lucaballan.altervista.org/datasets.html 。原始資料及再散布條件未確認，只保存來源，不鏡像資料、不宣稱已執行。

## 研究重現
在此目錄執行 `node bvh_fk.cjs source/02_07.bvh > all_poses.json`。無第三方相依套件。依照 BVH channel order 做局部旋轉矩陣、父子累乘 FK，使用原始單位與取樣時間，不強迫雙腳固定、不硬綁前臂劍刃夾角。原始資料不改寫。

## 第一次實測
{
  "sourceBlob": "e3f1ec0139b3e9b971f74ab6903172a4b32bdb52",
  "source": "CMU 02_07 via 2010 MotionBuilder-friendly BVH conversion",
  "sourceRows": 2252,
  "capturedRows": 2251,
  "syntheticTPoseRowsExcluded": 1,
  "channelCount": 96,
  "skeletonNodesIncludingEndSites": 38,
  "frameTime": 0.0083333,
  "captureDurationSeconds": 18.749925,
  "maxBoneLengthResidualSourceUnits": 4.440892098500626e-15,
  "window": {
    "sourceRows": [
      1769,
      1961
    ],
    "count": 193,
    "startSeconds": 14.7249411,
    "endSeconds": 16.3249347,
    "selection": "96 frames each side of largest central-difference right wrist speed among indices 120..2130; exploratory, not a certified single-handed strike",
    "minHandSeparationSourceUnits": 1.425433175494382,
    "maxHandSeparationSourceUnits": 4.784378723167722,
    "meanHandSeparationSourceUnits": 3.468225027302989,
    "peakRightWristSpeedSourceUnitsPerSecond": 43.6550008145305,
    "sameTimeLeftWristSpeedSourceUnitsPerSecond": 46.937042141394386
  },
  "weaponMeasured": false,
  "handednessOfWeapon": "unknown",
  "sourceFingerMotion": "not captured",
  "scope": "FK source skeleton only; no retarget to Apex, no collision/dynamics certification"
}

- `window.json` 193 個原始連續姿勢（20 個主要骨架節點）。
- `review.html` 自包含逐幀檢視器，下載後離線用瀏覽器開啟；不自動播放，兩個固定視角。
- `keyposes.svg` 九個取樣姿勢的雙視角對照；非生成圖片。
- `qa.json` 完整來源 FK 與候選區段摘要。

## 下一輪驗收門檻（不可跳過）
1. 來源影片或武器追蹤必須確認單手持劍、解剖右手與劍柄握持關係。此 BVH 無武器軌跡，CMU 手指未捕捉；雙腕同時移動，不能證明單手斬擊或刃面方向。不得把猜測的劍刃位置標為實測。
2. 確認全身動作自然性、支撐腳、髖胸時序、肩肘腕活動及遮擋；來源數值連續不代表專業劍術或人體動力學已驗證。
3. 選定片段後才將旋轉與根位移轉移至 Apex v15/v17 的實際 rig，檢查腳接觸、蒙皮、穿模與武器姿態，先交付逐張高解析度靜態渲染，紅右藍左，不生成插畫、不自動合成動畫。
4. 角色美術另行驗收，原始 v0.6 草圖是唯一基準，95% 是目標不是實測；不得用骨架幾何指標代替美術相似度。僅開發破界者，固定披風，保持已通過的動作、不收劍直到使用者確認。
