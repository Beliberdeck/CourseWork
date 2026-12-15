import argparse
import csv
import json
import platform
from pathlib import Path
from time import perf_counter
from datetime import datetime
import numpy as np
from core.instance import TSPInstance
from core.aco import ACO, ACOParams
from core.ga import GA, GAParams
from core.exact import held_karp
from core.heuristics import compute_nn_tour_length


def deviation(length, reference):
    return 100 * (length - reference) / reference


def run_trial(solver, budget, batch):
    # Считаем одинаковое число оценок маршрутов для ACO и GA.
    t = perf_counter()
    for _ in range(budget // batch):
        solver.step()
    history = solver.history
    best = solver.best_length
    first = next(h["iteration"] for h in history if h["best_length"] <= best * 1.01)
    return best, perf_counter()-t, solver.evaluations, first, history


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="experiments/configs/quick.json")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    folder = Path(args.out or ("results/" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    folder.mkdir(parents=True, exist_ok=True)
    data = folder / "data"
    data.mkdir(exist_ok=True)
    (folder/"metadata.json").write_text(json.dumps({
        "python": platform.python_version(), "numpy": np.__version__, "platform": platform.platform(),
        "processor": platform.processor(), "config": config
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    fields = ["study","n","task_seed","seed","algorithm","parameter","value","n_ants",
              "alpha","beta","rho","budget","evaluations","best_length","reference",
              "reference_type","deviation","seconds","first_1pct"]
    with (folder/"trials.csv").open("w", newline="", encoding="utf-8") as f, \
         (folder/"history.csv").open("w", newline="", encoding="utf-8") as h:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        hw = csv.writer(h)
        hw.writerow(["study","n","task_seed","seed","algorithm","parameter","value",
                     "iteration","best_length","mean_length"])

        for n in config["sizes"]:
            for task_seed in config["task_seeds"]:
                x = TSPInstance.random(n, task_seed)
                x.save_json(str(data/f"n{n}_seed{task_seed}.json"))
                nn = float(compute_nn_tour_length(x.distances))
                if n <= 13:
                    reference = held_karp(x)[1]
                    ref_type = "exact"
                else:
                    # Для больших задач используем длинный независимый прогон, не называем его оптимумом.
                    ref = ACO(x, ACOParams(n_ants=n, seed=999, variant="MMAS"))
                    ref.run(config["reference_iterations"])
                    reference = min(nn, ref.best_length)
                    ref_type = "best_known"

                budget = n * config["iterations"]
                specs = [("size", "NN", "", "", n, 1, 3, .5),
                         ("size", "AS", "", "", n, 1, 3, .5),
                         ("size", "MMAS", "", "", n, 1, 3, .5),
                         ("size", "GA", "", "", n, 1, 3, .5)]
                if n in config["sweep_sizes"]:
                    for parameter, values in config["sweep"].items():
                        for value in values:
                            params = {"n_ants":n, "alpha":1, "beta":3, "rho":.5}
                            params[parameter] = value
                            specs.append(("sweep","AS",parameter,value,params["n_ants"],
                                          params["alpha"],params["beta"],params["rho"]))
                for study, algorithm, parameter, value, m, alpha, beta, rho in specs:
                    for seed in (config["seeds"][:1] if algorithm == "NN" else config["seeds"]):
                        if algorithm == "NN":
                            t = perf_counter()
                            length = float(compute_nn_tour_length(x.distances))
                            elapsed, evaluations, first, history = perf_counter()-t, 1, 1, []
                        else:
                            if algorithm == "GA":
                                solver = GA(x, GAParams(population=m, seed=seed))
                            else:
                                solver = ACO(x, ACOParams(n_ants=m, alpha=alpha,beta=beta,
                                             rho=rho,seed=seed,variant=algorithm))
                            actual_budget = max(m, budget // m * m)
                            length, elapsed, evaluations, first, history = run_trial(solver, actual_budget, m)
                        writer.writerow(dict(study=study,n=n,task_seed=task_seed,seed=seed,
                            algorithm=algorithm,parameter=parameter,value=value,n_ants=m,alpha=alpha,
                            beta=beta,rho=rho,budget=budget,evaluations=evaluations,best_length=length,
                            reference=reference,reference_type=ref_type,deviation=deviation(length,reference),
                            seconds=elapsed,first_1pct=first))
                        for row in history:
                            hw.writerow([study,n,task_seed,seed,algorithm,parameter,value,row["iteration"],
                                         row["best_length"],row["mean_length"]])
                        f.flush()
                        h.flush()
                print(f"n={n}, task_seed={task_seed}: готово", flush=True)
    print(folder)


if __name__ == "__main__":
    main()
