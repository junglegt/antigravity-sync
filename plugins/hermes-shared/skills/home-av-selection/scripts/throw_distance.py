#!/usr/bin/env python3
"""投影画面尺寸 / 投射距离计算器（纯标准库）。

用法：
  python3 throw_distance.py --screen 100 110 120 150
  python3 throw_distance.py --distance 4.5 --ratio 1.0 1.3
  python3 throw_distance.py --distance 4.5 --target 120
  python3 throw_distance.py --screen 120 --height 2.7      # 校验层高是否放得下
"""
import argparse
import math
import sys


def dims(diag_in: float, ar=(16, 9)):
    """返回 (宽m, 高m)"""
    r = math.hypot(*ar)
    return (diag_in * 2.54 * ar[0] / r / 100.0,
            diag_in * 2.54 * ar[1] / r / 100.0)


def diag_from_width(width_m: float, ar=(16, 9)) -> float:
    r = math.hypot(*ar)
    return width_m * 100.0 * r / (2.54 * ar[0])


def main() -> int:
    p = argparse.ArgumentParser(description="投影尺寸/投射距离计算器")
    p.add_argument("--screen", nargs="+", type=float, metavar="寸",
                   help="按画面对角线寸数计算宽高与所需距离")
    p.add_argument("--ratio", nargs="+", type=float, default=[0.98, 1.3],
                   metavar="投射比", help="投射比区间，默认 0.98 1.3")
    p.add_argument("--distance", type=float, metavar="米",
                   help="镜头到墙的净距离")
    p.add_argument("--target", type=float, metavar="寸",
                   help="目标寸数，配合 --distance 反算所需投射比")
    p.add_argument("--height", type=float, metavar="米", help="净层高，校验画面+留边")
    p.add_argument("--margin", type=float, default=0.30, metavar="米",
                   help="上下单边留边，默认 0.30")
    a = p.parse_args()

    lo = min(a.ratio)
    hi = max(a.ratio)

    if a.screen:
        print(f"{'寸':>5} {'画面宽':>8} {'画面高':>8} {'需距(%.2f)' % lo:>12} {'需距(%.2f)' % hi:>12}")
        for d in a.screen:
            w, h = dims(d)
            print(f"{d:>5.0f} {w:>7.2f}m {h:>7.2f}m {w*lo:>11.2f}m {w*hi:>11.2f}m")
            if a.height is not None:
                need = h + 2 * a.margin
                ok = "OK" if need <= a.height else f"超 {need - a.height:.2f}m"
                print(f"        层高校验：画面高{h:.2f} + 留边{a.margin*2:.2f} = {need:.2f}m ≤ {a.height:.2f}m → {ok}")

    if a.distance is not None:
        w_min, w_max = a.distance / hi, a.distance / lo
        print(f"距离 {a.distance:.2f}m → 画面宽 {w_min:.2f}~{w_max:.2f}m = "
              f"{diag_from_width(w_min):.0f}~{diag_from_width(w_max):.0f} 寸")
        if a.target:
            tw, th = dims(a.target)
            need_ratio = a.distance / tw
            verdict = ("在机内变焦范围内" if lo <= need_ratio <= hi
                       else "超出机内变焦范围：挪机位 / 数码缩放 / 换长焦机")
            print(f"目标 {a.target:.0f} 寸（宽{tw:.2f}m）在该距离需要投射比 {need_ratio:.2f}:1 → {verdict}")
            if a.height is not None:
                need = th + 2 * a.margin
                print(f"层高校验：需 {need:.2f}m ≤ {a.height:.2f}m → "
                      f"{'OK' if need <= a.height else '放不下'}")

    if not a.screen and a.distance is None:
        p.print_help()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
