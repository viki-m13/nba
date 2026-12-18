#!/usr/bin/env python3
"""Write results/predict/SPEC.md (pre-registration) incl. SHA-256 of every frozen code/param file.  Must be run BEFORE final_run*.py."""
import hashlib, json, os, datetime
S = '/home/user/nba/src/predict'; R = '/home/user/nbadata/predict'
FILES = [f'{S}/{f}' for f in ['ratings.py', 'fit_model.py', 'avail.py', 'props_model.py', 'ladder.py', 'pricing.py', 'common.py', 'stack.py', 'sim.py', 'runner.py', 'panel.py',
                                'ingame.py', 'dev_stack.py', 'dev_gate.py', 'gate.json', 'final_run.py', 'final_run_ideas.py']] + \
        [f'{R}/{f}' for f in ['hparams.json', 'sched_coefs.json', 'avail_coef.json', 'props_hp.json']] + ['/home/user/nba/src/espn/wp.py', '/home/user/nba/src/espn/params/wp_params.json']
h = {os.path.basename(f): hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in FILES}
gate = json.load(open(f'{S}/gate.json'))
txt = open(f'{S}/SPEC_template.md').read().replace('{{GATE}}', json.dumps(gate, indent=1)).replace('{{HASHES}}', '\n'.join(f'- `{k}`  {v}' for k, v in h.items())) \
    .replace('{{TIME}}', datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC'))
open('/home/user/nba/results/predict/SPEC.md', 'w').write(txt); print('SPEC written', len(h), 'hashes')
