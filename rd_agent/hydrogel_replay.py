"""Fixed-budget, retrospective pool-based experiment replay.

Only the evaluator reads candidate outcomes. Policies receive observed labels and
unlabelled six-component vectors. No prospective experimental claims are made.
"""
from collections import Counter
from .hydrogel import COMMIT, split_snapshots, key

POLICIES = ('random', 'greedy', 'ucb')
BUDGET, BATCH, THRESHOLD = 40, 5, 250.0
SEEDS = tuple(range(1, 31))
LENGTH_SCALE, REGULARIZATION, BETA = .2, .1, 2.0


class LCG:
    """Explicit 32-bit PRNG, identical to connector reference; not cryptographic."""
    def __init__(self, seed):
        self.state = int(seed) & 0xffffffff

    def uniform(self):
        self.state = (1664525 * self.state + 1013904223) & 0xffffffff
        return self.state / 4294967296


def kernel(a, b):
    import numpy as np
    return np.exp(-((a[:, None, :] - b[None, :, :]) ** 2).sum(axis=2) / (2 * LENGTH_SCALE**2))


def posterior(x, y, query, scale):
    """RBF kernel ridge mean and GP-style latent uncertainty heuristic in kPa.

    Fixed hyperparameters. Noise/uncertainty are not calibrated confidence bounds.
    """
    import numpy as np
    x, y, q = np.asarray(x, float), np.asarray(y, float), np.asarray(query, float)
    if x.ndim != 2 or x.shape[1] != 6 or q.ndim != 2 or q.shape[1] != 6 or y.shape != (len(x),) or not len(x) or not len(q):
        raise ValueError('Invalid model input shapes')
    if not all(np.isfinite(a).all() for a in (x, y, q)) or not np.isfinite(scale) or scale < 0:
        raise ValueError('Nonfinite model input or invalid scale')
    m = y.mean()
    l = np.linalg.cholesky(kernel(x, x) + REGULARIZATION*np.eye(len(x)))
    a = np.linalg.solve(l.T, np.linalg.solve(l, y-m))
    cross = kernel(q, x)
    p = m + cross @ a
    v = np.linalg.solve(l, cross.T)
    sigma = scale*np.sqrt(np.maximum(0., 1.-(v*v).sum(axis=0)))
    if not np.isfinite(p).all() or not np.isfinite(sigma).all():
        raise ValueError('Nonfinite prediction')
    return p, sigma


def select_batch(policy, observed_x, observed_y, candidate_x, candidate_ids, size, scale, rng):
    """Pure selection. No candidate outcome argument or external data access."""
    if policy not in POLICIES or not 0 < size <= len(candidate_ids) or len(candidate_x) != len(candidate_ids) or len(set(candidate_ids)) != len(candidate_ids):
        raise ValueError('Invalid selection request')
    if policy == 'random':
        remaining = list(candidate_ids)
        return [remaining.pop(int(rng.uniform()*len(remaining))) for _ in range(size)]
    p, sigma = posterior(observed_x, observed_y, candidate_x, scale)
    scores = p if policy == 'greedy' else p + BETA*sigma
    return [candidate_ids[i] for i in sorted(range(len(candidate_ids)), key=lambda i: (-float(scores[i]), candidate_ids[i]))[:size]]


def replay(initial, pool, policy, budget=BUDGET, batch=BATCH, threshold=THRESHOLD, seed=1):
    """Simulate batch selection and only reveal outcomes after fixing the batch."""
    import numpy as np
    if policy not in POLICIES or type(budget) is not int or type(batch) is not int or not 0 < batch <= budget <= len(pool) or budget % batch:
        raise ValueError('Invalid policy or budget; budget must be a multiple of batch size')
    if not initial or not np.isfinite(threshold):
        raise ValueError('Invalid initial data or threshold')
    for r in [*initial, *pool]:
        if len(r) != 8 or not np.isfinite(r).all() or min(r[1:7]) < 0 or max(r[1:7]) > 1 or abs(sum(r[1:7])-1)>1e-6 or r[7]<0:
            raise ValueError('Invalid source row')
    all_keys = [key(r) for r in [*initial, *pool]]
    if len(set(all_keys)) != len(all_keys):
        raise ValueError('Initial and candidate compositions must be unique and disjoint')
    observed_x = [tuple(r[1:7]) for r in initial]
    observed_y = [float(r[7]) for r in initial]
    candidate_x = [tuple(r[1:7]) for r in pool]
    # Oracle is evaluator-only. No candidate target is passed to select_batch.
    oracle = tuple(float(r[7]) for r in pool)
    scale = float(np.std(observed_y))
    rng = LCG(seed)
    remaining = list(range(len(pool)))
    best = max(observed_y)
    curve, chosen, trace = [best], [], []
    hit = 0 if best >= threshold else None
    for spent in range(batch, budget+1, batch):
        ids = select_batch(policy, observed_x, observed_y, [candidate_x[i] for i in remaining], remaining, batch, scale, rng)
        if len(ids) != batch or len(set(ids)) != batch or not set(ids).issubset(remaining):
            raise RuntimeError('Policy returned invalid batch')
        # The entire batch is selected before revealing any of its outcomes.
        values = [oracle[i] for i in ids]
        chosen.extend(ids)
        observed_x.extend(candidate_x[i] for i in ids)
        observed_y.extend(values)
        removed = set(ids)
        remaining = [i for i in remaining if i not in removed]
        best = max(best, *values)
        curve.append(best)
        if hit is None and best >= threshold:
            hit = spent
        trace.append({'spent':spent,'selected_pool_indices':ids,'revealed_kpa':values,'best_kpa':best})
    return {'curve':curve,'chosen':chosen,'hit':hit,'final':best,'trace':trace}


def evaluate_replay(data):
    """Published-case protocol. Fixed settings, no model or policy tuning on pool."""
    import numpy as np
    initial, pool, increments = split_snapshots(data)
    if len(initial) != 180 or len(pool) != 161 or increments != {180:180,289:109,316:27,341:25}:
        raise ValueError('Expected pinned published four-snapshot split')
    greedy = replay(initial,pool,'greedy')
    ucb = replay(initial,pool,'ucb')
    random = [replay(initial,pool,'random',seed=s) for s in SEEDS]
    curves = np.asarray([r['curve'] for r in random])
    finals = [r['final'] for r in random]
    hits = [r['hit'] for r in random]
    pool_best = max(r[7] for r in pool)
    return {'source_commit':COMMIT,'initial':len(initial),'pool':len(pool),'scale':float(np.std([r[7] for r in initial])),
            'initial_best':greedy['curve'][0],'pool_best':pool_best,'budget':BUDGET,'batch':BATCH,'threshold':THRESHOLD,
            'greedy':greedy,'ucb':ucb,'random':{'seeds':len(SEEDS),'mean_curve':curves.mean(axis=0).tolist(),
            'median_curve':np.quantile(curves,.5,axis=0).tolist(),'q25_curve':np.quantile(curves,.25,axis=0).tolist(),
            'q75_curve':np.quantile(curves,.75,axis=0).tolist(),'hit_count':sum(h is not None for h in hits),
            'final_min':min(finals),'final_max':max(finals),'final_mean':float(np.mean(finals)), 'finals':finals,'hits':hits},
            'notes':['Retrospective finite pool selected by the original study. Not prospective experiments or independent external validation.',
            'UCB uncertainty is a fixed-kernel heuristic, not calibrated. Batch outcomes revealed only after selection; hit counted at end of batch.',
            'Later outcomes were previously examined for v0.5.0 diagnostics. This replay is exploratory, not a preregistered blind trial.',
            'No new formulations outside the observed pool. Random runs are descriptive, not a statistical superiority claim.']}
