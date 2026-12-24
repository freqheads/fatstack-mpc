import importlib.util,unittest,numpy as np
p='/private/tmp/fatstack-r3-019/dsp-lab/src/dsp_lab/coefficient_audit.py'
s=importlib.util.spec_from_file_location('audit',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Contract(unittest.TestCase):
 def test_witness(self):
  target=np.array([.1,.2,.1]);q=target.astype('f4');r,w=m.coefficient_audit(target,q,1)
  self.assertTrue(r['bit_symmetric']);self.assertAlmostEqual(float(np.dot(q.astype(float)-target,w)),r['quantization_l1']);self.assertTrue(w.flags.owndata)
 def test_signed_zero(self):
  r,_=m.coefficient_audit([0,1,0],np.array([0,1,-0.],dtype='f4'),1);self.assertFalse(r['bit_symmetric'])
 def test_invalid(self):
  for a,q,f in [([1],[1.],1),([1],np.array([1.],dtype='f4'),0),([float('nan')],np.array([1.],dtype='f4'),1)]:
   with self.assertRaises(ValueError):m.coefficient_audit(a,q,f)
if __name__=='__main__':unittest.main()
