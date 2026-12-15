import argparse
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    folder = Path(parser.parse_args().folder)
    with (folder/"trials.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    # Группируем прогоны и строим среднее со стандартным отклонением.
    groups = defaultdict(list)
    for r in rows:
        key = (r["study"], int(r["n"]), r["algorithm"], r["parameter"], r["value"])
        groups[key].append(r)
    with (folder/"summary.csv").open("w",encoding="utf-8",newline="") as f:
        w = csv.writer(f)
        w.writerow(["study","n","algorithm","parameter","value","runs","mean_length",
                    "mean_deviation","std_deviation","best_deviation","median_deviation","mean_seconds"])
        for key, group in groups.items():
            ds = [float(r["deviation"]) for r in group]
            w.writerow([*key,len(group),np.mean([float(r["best_length"]) for r in group]),
                        np.mean(ds),np.std(ds,ddof=1) if len(ds)>1 else 0,min(ds),np.median(ds),
                        np.mean([float(r["seconds"]) for r in group])])

    for metric, label in [("deviation","Отклонение от эталона, %"),("seconds","Время, с")]:
        plt.figure(figsize=(7,4))
        for algorithm in ["NN","AS","MMAS","GA"]:
            sizes = sorted(k[1] for k in groups if k[0]=="size" and k[2]==algorithm)
            values = [[float(r[metric]) for r in groups["size",n,algorithm,"",""]] for n in sizes]
            plt.errorbar(sizes,[np.mean(v) for v in values],yerr=[np.std(v) for v in values],
                         marker="o",label=algorithm,capsize=3)
        plt.xlabel("Число городов"); plt.ylabel(label); plt.grid(alpha=.3); plt.legend()
        plt.tight_layout(); plt.savefig(folder/f"size_{metric}.png",dpi=300); plt.close()

    for n in sorted({k[1] for k in groups if k[0]=="sweep"}):
        for parameter in ["alpha","beta","rho","n_ants"]:
            keys = sorted((k for k in groups if k[0]=="sweep" and k[1]==n and k[3]==parameter),
                          key=lambda k:float(k[4]))
            if not keys: continue
            values = [[float(r["deviation"]) for r in groups[k]] for k in keys]
            plt.figure(figsize=(6,4))
            plt.errorbar([float(k[4]) for k in keys],[np.mean(v) for v in values],
                         yerr=[np.std(v) for v in values],marker="o",capsize=3)
            plt.xlabel(parameter); plt.ylabel("Отклонение, %"); plt.title(f"n = {n}")
            plt.grid(alpha=.3);plt.tight_layout()
            plt.savefig(folder/f"n{n}_{parameter}.png",dpi=300);plt.close()

    with (folder/"history.csv").open(encoding="utf-8") as f:
        histories = list(csv.DictReader(f))
    plt.figure(figsize=(7,4))
    if histories:
        n = max(int(r["n"]) for r in histories if r["study"]=="size")
        task_seed = min(int(r["task_seed"]) for r in histories if int(r["n"])==n)
        seed = min(int(r["seed"]) for r in histories)
        for algorithm in ["AS","MMAS","GA"]:
            series = [r for r in histories if r["study"]=="size" and int(r["n"])==n
                      and int(r["task_seed"])==task_seed and int(r["seed"])==seed and r["algorithm"]==algorithm]
            if series:
                plt.plot([int(r["iteration"]) for r in series],[float(r["best_length"]) for r in series],label=algorithm)
        plt.xlabel("Итерация");plt.ylabel("Лучшая длина");plt.legend();plt.grid(alpha=.3)
        plt.tight_layout();plt.savefig(folder/"convergence.png",dpi=300)
    plt.close()


if __name__ == "__main__":
    main()
