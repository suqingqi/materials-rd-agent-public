import cmath, math, unittest, importlib.util
from rd_agent.optics import solve, optical_index, run_optics
from rd_agent.tools import ToolRegistry

# Independent characteristic matrix reference, no reuse of interface recursion.
def matrix_reference(w, ns, ds):
    a,b,c,d=1+0j,0j,0j,1+0j
    for n,h in zip(ns[1:-1],ds):
        phase=2*math.pi*n*h/w
        e,f,g,k=cmath.cos(phase),-1j*cmath.sin(phase)/n,-1j*n*cmath.sin(phase),cmath.cos(phase)
        a,b,c,d=a*e+b*g,a*f+b*k,c*e+d*g,c*f+d*k
    n0,ne=ns[0],ns[-1]; B=a+b*ne; C=c+d*ne
    r=(n0*B-C)/(n0*B+C); t=2*n0/(n0*B+C)
    return abs(r)**2,(ne/n0).real*abs(t)**2

def task(): return {'incident':{'n':1,'k':0},'layers':[{'medium':{'n':1.38,'k':0},'thickness_nm':100}],'exit':{'n':1.52,'k':0},'wavelengths_nm':[400,550,700]}
class Optics(unittest.TestCase):
    def test_fresnel(self):
        r=solve(550,[1,1.52],[]); self.assertAlmostEqual(r['R'],((1-1.52)/(1+1.52))**2,12); self.assertAlmostEqual(r['R']+r['T'],1,12)
    def test_quarter_wave_zero(self):
        n=math.sqrt(1.52); r=solve(550,[1,n,1.52],[550/(4*n)]); self.assertLess(r['R'],1e-24); self.assertAlmostEqual(r['T'],1,12)
    def test_quarter_wave_nonideal(self):
        n=1.38; r=solve(550,[1,n,1.52],[550/(4*n)]); self.assertAlmostEqual(r['R'],((1.52-n*n)/(1.52+n*n))**2,12)
    def test_zero_thickness(self): self.assertAlmostEqual(solve(550,[1,2.1,1.52],[0])['R'],solve(550,[1,1.52],[])['R'],12)
    def test_lossless_balance(self):
        for w in range(400,701,5):
            r=solve(w,[1,1.38,2.1,1.52],[100,65]); self.assertAlmostEqual(r['R']+r['T'],1,12); self.assertLess(r['A'],1e-12)
    def test_independent_matrix(self):
        for ns,ds in [([1,1.38,2.1,1.52],[100,65]),([1,1.8+0.2j,1.38,1.52],[75,100]),([1,2+0.9j,1.52],[300])]:
            for w in range(400,701,10):
                r=solve(w,ns,ds); R,T=matrix_reference(w,ns,ds); self.assertAlmostEqual(r['R'],R,12); self.assertAlmostEqual(r['T'],T,12)
    def test_absorption(self):
        r=solve(550,[1,2+0.5j,1.52],[300]); self.assertGreater(r['A'],0); self.assertAlmostEqual(sum(r.values()),1,12)
    def test_opaque_stability(self):
        r=solve(550,[1,2+5j,1.52],[1e6]); self.assertEqual(r['T'],0); self.assertAlmostEqual(r['R'],abs((1-(2+5j))/(1+(2+5j)))**2,12)
    def test_bk7_reference(self): self.assertAlmostEqual(optical_index({'material':'N_BK7_SCHOTT'},587.6).real,1.5168,places=4)
    def test_mgf2_dispersion(self): self.assertGreater(optical_index({'material':'MgF2_Dodge_o'},400).real,optical_index({'material':'MgF2_Dodge_o'},700).real)
    def test_tool_contract(self):
        r=ToolRegistry(None).run('optical_spectrum',task()); self.assertEqual(r.status,'OK'); self.assertEqual(len(r.data['spectrum']),3); self.assertEqual(r.data['origin'],'physics_calculation')
    def test_provenance(self):
        a=task(); a['layers'][0]['medium']={'material':'MgF2_Dodge_o'}; r=run_optics(a); self.assertEqual(r.status,'OK'); self.assertIn('Dodge-o',r.data['sources'][0]['source'])
    def test_bad_waves(self):
        for w in [[],[550,400],[550,550],[True],[float('nan')],[0]]:
            a=task(); a['wavelengths_nm']=w; self.assertEqual(run_optics(a).status,'INVALID_INPUT')
    def test_bad_layer(self):
        for v in [-1,float('inf'),True]:
            a=task(); a['layers'][0]['thickness_nm']=v; self.assertEqual(run_optics(a).status,'INVALID_INPUT')
    def test_bad_k(self):
        a=task(); a['layers'][0]['medium']['k']=-0.1; self.assertEqual(run_optics(a).status,'INVALID_INPUT')
    def test_absorbing_exit(self):
        a=task(); a['exit']['k']=0.01; self.assertEqual(run_optics(a).status,'INVALID_INPUT')
    def test_missing_k(self):
        a=task(); del a['layers'][0]['medium']['k']; self.assertEqual(run_optics(a).status,'INVALID_INPUT')
    def test_unknown_material(self):
        a=task(); a['layers'][0]['medium']={'material':'unknown'}; self.assertEqual(run_optics(a).status,'INVALID_INPUT')
    def test_no_extrapolation(self):
        a=task(); a['exit']={'material':'N_BK7_SCHOTT'}; a['wavelengths_nm']=[800]; self.assertEqual(run_optics(a).status,'INVALID_INPUT')
    def test_no_angle(self):
        a=task(); a['angle']=45; self.assertEqual(run_optics(a).status,'INVALID_INPUT')
    @unittest.skipUnless(importlib.util.find_spec('tmm'),'optional external tmm not installed')
    def test_external_tmm(self):
        from tmm import coh_tmm
        for ns,ds in [([1,1.38,2.1,1.52],[100,65]),([1,1.8+0.2j,1.38,1.52],[75,100])]:
            for w in range(400,701,10):
                x=solve(w,ns,ds); ref=coh_tmm('s',ns,[float('inf'),*ds,float('inf')],0,w)
                self.assertAlmostEqual(x['R'],ref['R'],10); self.assertAlmostEqual(x['T'],ref['T'],10)
