# 墙面区域与显式洞口

`from ezarch.wall_regions import wall_region, wall_band, opening_region, compose_wall_regions`。输入选定 Shapely 路径或区域，返回加厚、合并、裁剪与开洞的几何结果，不读写源文件；源码见 [wall_regions.py](../src/ezarch/wall_regions.py)。结果可继续运算，或经 [polygon_symbol](#转成可编辑图元) 接到现有图纸。

墙厚基准、转折交汇、共用墙与真实分缝的关系见 [墙、柱与轴网的关系](wall-column-grid-relationships.md)。

## 输入与接口

坐标和所有长度参数使用同一个调用者选择的单位。支持有限、有效、非空的 XY 直边几何；不隐式投影 Z/M、吸附坐标、关闭缝隙、过滤小面或调用 make_valid。无效输入报错并保留源对象。曲线、非对称偏移及其他构造可接续原生几何操作。

| 接口 | 几何含义 |
|---|---|
| `wall_region(path, width=..., cap=..., join=..., mitre_limit=5)` | LineString、LinearRing 或 MultiLineString 两侧各 width/2 加厚。cap 显式选择 flat/square，join 显式选择 mitre/bevel；交汇处取实际面域并集。mitre_limit 是 GEOS 尖角延伸比，不是建筑标准。 |
| `wall_band(region, inside=..., outside=..., join=..., mitre_limit=5)` | Polygon/MultiPolygon 的外扩区域减去内缩区域。偏移非负且至少一项大于零；所有边界都参与，包括内孔。内缩可能吞掉窄区域，返回实际几何，不保证内部一定保留空腔。 |
| `opening_region(start, end, depth=..., offset=0)` | 两端限定跨度，垂直方向厚度为 depth 的矩形切割面；正 offset 沿 start→end 的左侧移动中心。跨度、深度和偏移均显式给出，不从门窗符号、名称或墙厚猜测。 |
| `compose_wall_regions(regions, cuts=None, clip=None)` | regions 是本次选择的 `局部来源ID:区域` 映射，至少一项；可选 cuts 同样映射，clip 是区域。函数合并所选区域、与 clip 求交、扣除 cuts 并集；ID 仅用于关联这次计算的来源。 |

所有函数返回新结果，不改输入。返回区域可以直接用于原生布尔运算、测量或绘制。`compose_wall_regions` 返回的 `WallComposition` 包含：

- `geometry`：本次实际剩余墙面。全被切掉、裁剪范围不相交或只有边界接触时可为空面；不把零面积线点当墙面。
- `by_source`：各所选来源经过相同裁剪和扣除后的面域。它们可以重叠，面积不可直接相加；不表示自动识别出的独立墙体。
- `cut_effects`：每个切割面与裁剪后、扣除前面域的交集，可能含零面积接触；重叠切割面的影响不可重复累加。
- `removed`：实际扣除的面域；`clipped_out`：由 clip 排除的面域；`unused_cuts`：本次未切掉任何面积的切割 ID，包括仅接触边界的情况。

浅切会保留为浅切，未切中的洞口会保留其 ID，不扩大、不延伸、不声称已贯穿。结果解释了所给几何发生什么，不判断墙体构造、洞口用途、通行净宽、结构或建筑合理性；这些仍由 AI 结合需求和证据判断。

## 转成可编辑图元

`from ezarch.symbols import polygon_symbol`。`polygon_symbol(geometry, *, unit_mm, role="outline", fill=None)` 将有效 Polygon/MultiPolygon 的坐标乘以 unit_mm 转为局部 mm；unit_mm 是每输入单位的 mm 数。不居中、不移原点，几何本来含平移时该平移仍在。空面返回无图元的 Symbol。生成直边 LWPOLYLINE 轮廓与可选实心 HATCH，内孔是真实内环；原生曲线填充可另用 ezdxf。

`fill` 是调用者定义的填充角色；与 `role` 的表达由 [SymbolStyle 与 place_symbol](editable-components.md#几何表达与目标文档) 决定。原生实体可直接编辑、写入自选图层/块或自行导出；不自动覆盖旧墙、编号、加门窗或创建成果文件。也可跳过 Symbol，直接使用 Shapely 结果或已有 Drawing 接口。

## 与既有墙相接

内置体量（舞台、加工间、卫生组团等）贴靠外墙时，墙线取外墙内表面的实际坐标，不要再从边中点和墙厚重新偏移一次：手写的偏移量会与内表面留缝，图上读成两道墙。`wall_band` 结果的内表面就是 `interiors`。

```python
from ezarch.wall_regions import wall_region
from shapely.geometry import LineString

inner = host.interiors[0]                  # 外墙内表面：现成坐标
p, q = list(inner.coords)[4:6]             # 选定的那一段
side = wall_region(LineString([p, q]), width=120, cap="flat", join="mitre")
```

一个直线段加厚出来就是一个矩形；墙带只做一侧要自己取边界段，`wall_band` 对所有边界一起偏移，没有分区参数。开口也按段直接画，比"整墙再扣洞"更好核对每一段的长度。

扣洞本身不会把墙切碎：120 墙扣掉 5 m 开口后仍是连通面。图上读成断墙时，先核对墙厚与笔宽是否与比例相称、贴墙那段是否另画了一条带，而不是继续改几何。结果连成一块还是几块、与另一实体是否接触，用原生几何直接问：`len(geom.geoms)`、`geom.distance(other)`，单位随输入。

## 来源与验证边界

路径双侧加厚、合并、裁剪及显式门窗矩形扣除来自小学 CAD 修订；边界内外偏移墙带同时来自住宅底图重建。提取保留几何运算，去掉项目坐标、固定 240/300 mm 厚度、门窗推断、楼层策略及调用编排。住宅原脚本另有精度网格、小面删除、buffer 补缝等修复行为，这些没有移入本模块。

维护验证分别记录与历史成果的实际面域对照，以及新接口的角部/交汇、不同厚度、旋转与单位、孔洞、部分/未命中/重叠切割、空结果和原对象保留测试。历史复现不等于所有几何或构造已验证，生成成功也不代表图纸完整或设计合格。私有图纸、项目脚本与验证产物不随 skill 分发。
