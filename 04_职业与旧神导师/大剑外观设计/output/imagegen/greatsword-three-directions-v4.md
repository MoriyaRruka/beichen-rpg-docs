# 制式大剑三种外观方向对照

日期：2026-11-30。用户要求三种方向各生成一张；保持 Minecraft 方块像素风与左正视、右侧厚度排版。均为待选择的外观参考稿。

| 方向 | 本轮选用图 | 最终提示词 |
| --- | --- | --- |
| 1 对称双刃型 | [greatsword-symmetric-v5.png](greatsword-symmetric-v5.png) | [生成提示词](greatsword-symmetric-v4.prompt.txt)；[修边编辑提示词](greatsword-symmetric-v5.prompt.txt) |
| 2 厚背单刃型 | [greatsword-cleaver-v4.png](greatsword-cleaver-v4.png) | [提示词](greatsword-cleaver-v4.prompt.txt) |
| 3 军用工兵型 | [greatsword-engineer-v4.png](greatsword-engineer-v4.png) | [提示词](greatsword-engineer-v4.prompt.txt) |

调用方式：CLI fallback，未修改的 imagegen/scripts/image_gen.py。三种不同提示词用 generate-batch；--concurrency 3 --max-attempts 1，每个提示词一张。实际请求模型均为 gpt-image-2.6-flare，1536x1024，medium，PNG，--no-augment。复用已有中转及环境变量，没有变更全局配置，未记录凭证或接口地址。

三张初稿真实完成，CLI 报告分别用时：双刃 23.5 秒，单刃 14.3 秒，工兵 19.4 秒。双刃 v4 因长刃边出现重复凸齿未选用，原图保留。对其使用一次 edit 与修边提示词得到 v5，耗时 24.2 秒，已移除重复凸齿。v4 原图仅作为该次编辑输入，最终交付采用 v5。

已实际逐张查看：双刃为平行对称长刃与中央尖头；单刃为厚直剑背与偏置斜切刃尖；工兵为根部矩形开孔、加固铁带和方块螺栓。三张都提供正视与侧厚度参考。

限制：生成图尚未由同一可编辑模型反向核对正交一致性，不能视为已冻结的厚度与握持规格。尚未选择最终造型、制作模型或做游戏内验收。侧视仍可见少量相邻面，属于概念参考，后续建模需实际正交投影核对。

下一步：用户挑选外观方向后再校准比例、模型结构与双手握持。