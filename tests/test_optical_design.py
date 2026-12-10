import copy,json,math,unittest
from pathlib import Path
from rd_agent.optical_design import run_design
from rd_agent.optics import optical_index
from rd_agent.tools import ToolRegistry
from test_optics import matrix_reference

ROOT=Path(__file__).resolve().parents[1]
def task(): return json.loads((ROOT/'examples/mgf2_inverse.json').read_text())
class Design(unittest.TestCase):
    def test_quarter_wave(self):
        a=task(); a['structure']={'incident':{'n':1,'k':0},'layers':[{'medium':{'n':1.375,'k':0},'thickness_nm':20}],'exit':{'n':1.375**2,'k':0},'wavelengths_nm':[550]}; a['constraints']={}
        r=run_design(a); self.assertEqual(r.status,'OK'); self.assertEqual(r.data['recommendations'][0]['thickness_nm'],100); self.assertLess(r.data['recommendations'][0]['mean_R'],1e-24)
    def test_grid_and_ranking(self):
        r=run_design(task()); self.assertEqual(r.status,'OK'); d=r.data; self.assertEqual(d['evaluated_count'],101); self.assertGreater(d['feasible_count'],0); self.assertEqual(len(d['recommendations']),3)
        feasible=sorted([x for x in d['scan'] if x['feasible']],key=lambda x:(x['mean_R'],x['thickness_nm'])); self.assertEqual([x['thickness_nm'] for x in feasible[:3]],[x['thickness_nm'] for x in d['recommendations']])
    def test_constraints(self):
        d=run_design(task()).data
        for x in d['recommendations']: self.assertLessEqual(x['mean_R'],.018); self.assertLessEqual(x['max_R'],.025)
    def test_infeasible(self):
        a=task(); a['constraints']={'max_R':.005}; r=run_design(a); self.assertEqual(r.status,'OK'); self.assertEqual(r.data['outcome'],'no_feasible_design_on_grid'); self.assertEqual(r.data['recommendations'],[]); self.assertEqual(r.data['feasible_count'],0)
    def test_independent_matrix(self):
        a=task(); d=run_design(a).data
        for c in d['recommendations']:
            spec=c['structure']; ds=[l['thickness_nm'] for l in spec['layers']]
            for row in c['spectrum']:
                w=row['wavelength_nm']; ns=[optical_index(s,w) for s in [spec['incident'],*[l['medium'] for l in spec['layers']],spec['exit']]]; R,T=matrix_reference(w,ns,ds); self.assertAlmostEqual(R,row['R'],12); self.assertAlmostEqual(T,row['T'],12)
    def test_fixed_layer(self):
        a=task(); a['structure']['layers'].append({'medium':{'n':2.0,'k':0.01},'thickness_nm':80}); a['layer_index']=1; a['constraints']={}; r=run_design(a); self.assertEqual(r.status,'OK'); self.assertEqual(r.data['recommendations'][0]['structure']['layers'][0]['thickness_nm'],50)
    def test_max_transmission(self):
        a=task(); a['objective']='max_mean_T'; a['constraints']={'min_T':.975}; d=run_design(a).data; self.assertGreater(d['feasible_count'],0); self.assertAlmostEqual(d['recommendations'][0]['mean_T'],max(x['mean_T'] for x in d['scan'] if x['feasible']))
    def test_input_unchanged(self):
        a=task(); before=copy.deepcopy(a); run_design(a); self.assertEqual(a,before)
    def test_registry(self): self.assertEqual(ToolRegistry(None).run('optical_inverse_design',task()).status,'OK')
    def test_invalid_grid(self):
        for g in [{'min':0,'max':10,'step':0},{'min':0,'max':10,'step':3},{'min':-1,'max':10,'step':1},{'min':0,'max':3000,'step':1},{'min':0,'max':10,'step':True}]:
            a=task(); a['grid_nm']=g; self.assertEqual(run_design(a).status,'INVALID_INPUT')
    def test_invalid_constraints(self):
        for c in [{'max_R':2},{'min_T':True},{'max_R':float('nan')},{'max_haze':.1}]:
            a=task(); a['constraints']=c; self.assertEqual(run_design(a).status,'INVALID_INPUT')
    def test_bad_index(self):
        for i in [-1,1,True]:
            a=task(); a['layer_index']=i; self.assertEqual(run_design(a).status,'INVALID_INPUT')
    def test_invalid_target(self):
        a=task(); a['objective']='min_haze'; self.assertEqual(run_design(a).status,'INVALID_INPUT')
    def test_bad_optical_domain(self):
        a=task(); a['structure']['wavelengths_nm']=[800]; self.assertEqual(run_design(a).status,'INVALID_INPUT')
    def test_top_k(self):
        a=task(); a['top_k']=0; self.assertEqual(run_design(a).status,'INVALID_INPUT')
    def test_single_point_grid(self):
        a=task(); a['grid_nm']={'min':100,'max':100,'step':1}; a['constraints']={}; d=run_design(a).data; self.assertEqual(d['evaluated_count'],1); self.assertEqual(d['recommendations'][0]['thickness_nm'],100)
    def test_source(self):
        d=run_design(task()).data; self.assertEqual(d['origin'],'physics_calculation'); self.assertEqual(len(d['sources']),2)
