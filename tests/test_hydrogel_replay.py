import unittest
import numpy as np
from rd_agent.hydrogel_replay import LCG, posterior, replay, select_batch, evaluate_replay
from rd_agent.hydrogel import predict
from rd_agent.replay_cli import compare_reference


def row(i,t,y): return (i,t,1-t,0,0,0,0,y)


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.initial=[row(i,.05+i*.03,10+i*2) for i in range(10)]
        self.pool=[row(i,.36+i*.03,30+i*3) for i in range(10)]

    def test_rng_reference(self): self.assertEqual(LCG(1).uniform(),1015568748/4294967296)
    def test_constant_posterior(self):
        p,s=posterior([r[1:7] for r in self.initial],[42]*10,[self.pool[0][1:7]],1)
        self.assertAlmostEqual(p[0],42); self.assertGreaterEqual(s[0],0)
    def test_mean_equals_previous_kernel_ridge(self):
        p,_=posterior([r[1:7] for r in self.initial],[r[7] for r in self.initial],[r[1:7] for r in self.pool],1)
        np.testing.assert_allclose(p,predict('rbf_kernel_ridge',self.initial,self.pool),atol=1e-10)
    def test_uncertainty_larger_at_distant_query(self):
        x=[r[1:7] for r in self.initial]; _,s=posterior(x,[r[7] for r in self.initial],[x[0],(0,0,1,0,0,0)],1)
        self.assertGreater(s[1],s[0]); self.assertLessEqual(s[1],1)
    def test_no_candidate_outcome_in_first_batch(self):
        changed=[(*r[:7],999-r[7]) for r in self.pool]
        for policy in ('random','greedy','ucb'):
            a=replay(self.initial,self.pool,policy,4,2);b=replay(self.initial,changed,policy,4,2)
            self.assertEqual(a['chosen'][:2],b['chosen'][:2])
    def test_unselected_labels_do_not_affect_second_batch(self):
        for policy in ('greedy','ucb'):
            a=replay(self.initial,self.pool,policy,4,2); selected=set(a['chosen'][:2])
            changed=[r if i in selected else (*r[:7],999-r[7]) for i,r in enumerate(self.pool)]
            b=replay(self.initial,changed,policy,4,2)
            self.assertEqual(a['chosen'],b['chosen'])
    def test_unique_budget(self):
        for p in ('random','greedy','ucb'):
            a=replay(self.initial,self.pool,p,6,2); self.assertEqual(len(set(a['chosen'])),6); self.assertEqual(len(a['curve']),4)
    def test_curve_monotonic_and_real(self):
        a=replay(self.initial,self.pool,'ucb',6,2)
        self.assertEqual(sorted(a['curve']),a['curve']);self.assertEqual(a['final'],max([r[7] for r in self.initial]+[self.pool[i][7] for i in a['chosen']]))
    def test_full_pool_optimum(self):
        for p in ('random','greedy','ucb'):
            self.assertEqual(replay(self.initial,self.pool,p,10,2)['final'],57)
    def test_seed_determinism(self):
        self.assertEqual(replay(self.initial,self.pool,'random',6,2,seed=3),replay(self.initial,self.pool,'random',6,2,seed=3))
    def test_batch_hit_accounting(self):
        a=replay(self.initial,self.pool,'random',6,2,threshold=29)
        self.assertEqual(a['hit'],2);self.assertEqual(replay(self.initial,self.pool,'random',6,2,threshold=1)['hit'],0)
        self.assertIsNone(replay(self.initial,self.pool,'random',6,2,threshold=100)['hit'])
    def test_invalid_budget(self):
        for budget,batch in [(11,1),(5,2),(0,1),(4,0)]:
            with self.assertRaises(ValueError): replay(self.initial,self.pool,'random',budget,batch)
    def test_overlap_reject(self):
        with self.assertRaises(ValueError): replay(self.initial,self.pool+[self.initial[0]],'random',4,2)
    def test_nonfinite_reject(self):
        with self.assertRaises(ValueError): replay(self.initial,[(*self.pool[0][:7],float('nan')),*self.pool[1:]],'random',4,2)
    def test_published_split_guard(self):
        with self.assertRaises(ValueError): evaluate_replay({10:self.initial,20:self.initial+self.pool})
    def test_invalid_selection(self):
        with self.assertRaises(ValueError): select_batch('random',[],[],[(),()],[1,1],1,1,LCG(1))
    def test_full_shape_synthetic_fixture(self):
        # Synthetic fixture exercises end-to-end shape only; never evidence of performance.
        rows=[row(i,(i+1)/342,10+i/5) for i in range(341)]
        data={n:rows[:n] for n in (180,289,316,341)}
        out=evaluate_replay(data)
        self.assertEqual(out["random"]["seeds"],30)
        self.assertEqual(len(out["ucb"]["chosen"]),40)
        self.assertEqual(len(out["ucb"]["trace"]),8)
    def test_reference_comparison(self):
        compare_reference({'a':[1,2.0000001],'extra':1},{'a':[1,2.0]})
        with self.assertRaises(ValueError):compare_reference({'a':[2,2.]},{'a':[1,2.]})

if __name__=='__main__':unittest.main()
