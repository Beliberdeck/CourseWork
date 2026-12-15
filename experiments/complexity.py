import csv
from pathlib import Path
from statistics import median
from time import perf_counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from core.aco import ACO, ACOParams
from core.instance import TSPInstance


def main():
    out = Path("results/complexity")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for mode in ["m=n", "m=10"]:
        for n in [10,20,50,100,200]:
            times = []
            for seed in range(5):
                a = ACO(TSPInstance.random(n,42), ACOParams(n_ants=n if mode=="m=n" else 10,seed=seed))
                start = perf_counter()
                a.step()
                times.append(perf_counter()-start)
            rows.append((mode,n,median(times)))
    with (out/"complexity.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["mode","n","seconds"]);w.writerows(rows)
    for mode in ["m=n","m=10"]:
        points=[r for r in rows if r[0]==mode]
        plt.loglog([r[1] for r in points],[r[2] for r in points],marker="o",label=mode)
    plt.xlabel("Число городов");plt.ylabel("Время одной итерации, с")
    plt.grid(alpha=.3);plt.legend();plt.tight_layout();plt.savefig(out/"complexity.png",dpi=300)


if __name__ == "__main__":
    main()
