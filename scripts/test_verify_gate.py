"""Who does the Stop gate blame? Runs the real tej-core hook scripts through every known shape of
"parallel sessions in one repo", each in its own temporary HOME and git repo.

  python scripts/test_verify_gate.py                  the scripts in this repo
  python scripts/test_verify_gate.py --against DIR    also an older copy of plugins/tej-core/scripts

`ok` rows must not block (a file this session did not write, or a reviewed one); `BLOCK` rows must
(its own unreviewed edits). The gate has blamed the wrong session three times (0.14.1, 0.15.0,
0.16.1): add the row first when it does again. Takes about two minutes.
"""
import subprocess,json,os,sys,time,tempfile,shutil
from concurrent.futures import ThreadPoolExecutor
S=tempfile.gettempdir().replace('\\','/')
NEW=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'plugins','tej-core','scripts').replace('\\','/')
OLD=sys.argv[sys.argv.index('--against')+1] if '--against' in sys.argv else None
WIN=os.name=='nt'

BASH=shutil.which('bash')
def native(p): return p.replace('/','\\') if WIN else p
def link(to,at): subprocess.run(['cmd','/c','mklink','/J',native(at),native(to)],capture_output=True,check=True) if WIN else os.symlink(to,at)
# bash 3.2 (macOS) cannot see a write in the very clock tick of the pre stamp, a few ms. Claude Code starts
# a command later than that; the harness does not, so on 3.2 it waits 50 ms first.
OLD_BASH=subprocess.run([BASH,'-c','echo ${BASH_VERSINFO[0]}'],capture_output=True,text=True).stdout.strip()=='3'
class W:
    def __init__(s,scripts,name):
        s.sc=scripts; s.new=scripts==NEW; s.d=tempfile.mkdtemp(prefix='tej_gate_',dir=S).replace('\\','/'); s.r=s.d+'/Repo'; s.h=s.d+'/home'
        os.makedirs(s.r+'/.context/2-specs'); os.makedirs(s.r+'/.context/4-scratchpad'); os.makedirs(s.r+'/src'); os.makedirs(s.h)
        open(s.r+'/.context/tej-core.json','w').write('{\n  "repos": [],\n  "source_extensions": "ts|tsx|py",\n  "forbid_project_memory": true\n}\n')
        open(s.r+'/.gitignore','w').write('.context/4-scratchpad/\n')
        for f in 'abc': open(f'{s.r}/src/{f}.ts','w',newline='\n').write('x\n')
        open(s.r+'/.context/2-specs/BUG-a.md','w').write('status: in_progress\n')
        s.env={**os.environ,'HOME':s.h,'CLAUDE_PROJECT_DIR':native(s.r),'GIT_CONFIG_NOSYSTEM':'1'}
        for c in (['init','-q'],['config','core.autocrlf','false'],['add','-A'],['-c','user.name=t','-c','user.email=t@t','commit','-qm','i']): subprocess.run(['git']+c,cwd=s.r,env=s.env,check=True)
    def hook(s,script,arg,o):
        return subprocess.run([BASH,f'{s.sc}/{script}']+([arg] if arg else []),input=json.dumps(o),text=True,capture_output=True,env=s.env,cwd=s.r)
    def start(s,*ids):
        for i in ids:
            d=f'{s.h}/.claude/tej-core/state/{i}'; os.makedirs(d); open(d+'/start','w').close()
        open(s.r+'/.context/4-scratchpad/.session-start','w').close(); time.sleep(1.1)
    def edit(s,i,p,t='y\n'):
        q=f'{s.r}/{p}'; open(q,'a').write(t); s.hook('track.sh',None,{'session_id':i,'tool_name':'Edit','tool_input':{'file_path':native(q)}}); time.sleep(1.1)
    n=0
    def begin(s,cmd,tool='Bash',i=None):
        s.n+=1; o={'session_id':i or 'B','permission_mode':'auto','cwd':native(s.r),'tool_name':tool,'tool_input':{'command':cmd},'tool_use_id':'toolu_%d'%s.n}
        s.hook('outward.sh','pre',o); time.sleep(0.05 if OLD_BASH else 0); t=time.time()
        return t,subprocess.Popen([BASH,'-c',cmd] if tool=='Bash' else ['powershell','-NoProfile','-Command',cmd],cwd=s.r,env=s.env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL),o,s.n
    def end(s,i,h,late=0):
        t,p,o,_=h; rc=p.wait(); d=int((time.time()-t)*1000); time.sleep(late); assert o['session_id']==i
        if rc and not s.new: return   # HEAD registers no PostToolUseFailure hook
        s.hook('outward.sh','fail' if rc else 'post',{**o,'duration_ms':d})
    def sh(s,i,cmd,tool='Bash',gap=1.1,late=0): s.end(i,s.begin(cmd,tool,i),late); time.sleep(gap)
    def receipt(s,i,spec='.context/2-specs/BUG-a.md'):
        q=s.r+'/.context/4-scratchpad/.evaluator-passed'; open(q,'w').write(spec+'\n'); s.hook('track.sh',None,{'session_id':i,'tool_name':'Write','tool_input':{'file_path':q}}); time.sleep(1.1)
    def launch(s,i): s.hook('track.sh',None,{'session_id':i,'tool_name':'Agent','tool_input':{'subagent_type':'tej-core:evaluator'}}); time.sleep(1.1)
    def stop(s,i):
        r=s.hook('verify.sh',None,{'session_id':i,'stop_hook_active':False}); assert r.returncode in(0,2),r
        return ('BLOCK ' if r.returncode else 'ok ')+' '.join(l.strip()[:120] for l in r.stderr.splitlines() if l.startswith('  -'))
R=[]
def sc(want):
    def d(f): R.append((f.__name__,want,f)); return f
    return d
PATCH="cat > ../p.py <<'EOF'\nfor f in ['a.ts','b.ts']: open('src/'+f,'a').write('z\\n')\nEOF\npython ../p.py"
@sc('ok')
def reported_other_session_shell_patch(w): w.start('A','B'); w.edit('B','src/c.ts'); w.receipt('B'); w.sh('A',PATCH); return w.stop('B')
@sc('BLOCK')
def author_of_that_patch_still_blocked(w): w.start('A','B'); w.sh('A',PATCH); return w.stop('A')
@sc('ok')
def bystander_with_no_edits(w): w.start('A','B'); w.sh('A',PATCH); return w.stop('B')
@sc('ok')
def bystander_running_long_command_meanwhile(w):
    w.start('A','B'); h=w.begin('sleep 5; echo src/c.ts'); w.sh('A',PATCH); w.end('B',h); return w.stop('B')
@sc('ok')
def bystander_stats_the_file_afterwards(w): w.start('A','B'); w.sh('A',PATCH); time.sleep(2); w.sh('B','stat src/a.ts; git diff --stat -- src/b.ts'); return w.stop('B')
@sc('ok')
def bystander_names_file_while_other_Edits_it(w):
    w.start('A','B'); h=w.begin('sleep 4; echo src/a.ts'); w.edit('A','src/a.ts'); w.end('B',h); return w.stop('B')
@sc('ok')
def hand_edit_or_codex(w): w.start('B'); open(w.r+'/src/a.ts','a').write('q\n'); return w.stop('B')
@sc('ok')
def other_edits_my_file_after_my_PASS(w): w.start('A','B'); w.edit('B','src/a.ts'); w.receipt('B'); w.sh('A','echo z >> src/a.ts'); return w.stop('B')
@sc('ok')
def other_closes_spec_with_open_boxes(w): w.start('A','B'); w.sh('A',"printf 'status: closing\\n- [ ] x\\n' > .context/2-specs/BUG-z.md"); return w.stop('B')
@sc('BLOCK')
def own_spec_closed_with_open_boxes(w): w.start('A'); w.sh('A',"printf 'status: closing\\n- [ ] x\\n' > .context/2-specs/BUG-z.md"); return w.stop('A')
@sc('ok')
def others_receipt_names_missing_spec(w): w.start('A','B'); w.edit('B','src/a.ts'); w.receipt('B'); w.receipt('A','.context/2-specs/BUG-gone.md'); return w.stop('B')
@sc('BLOCK')
def own_edit_no_PASS(w): w.start('A'); w.edit('A','src/a.ts'); return w.stop('A')
@sc('BLOCK')
def own_edit_after_PASS(w): w.start('A'); w.edit('A','src/a.ts'); w.receipt('A'); w.edit('A','src/a.ts'); return w.stop('A')
@sc('ok')
def own_edit_then_PASS(w): w.start('A'); w.edit('A','src/a.ts'); w.receipt('A'); return w.stop('A')
@sc('BLOCK')
def own_sed_after_PASS(w): w.start('A'); w.edit('A','src/a.ts'); w.receipt('A'); w.sh('A',"sed -i 's/x/k/' src/a.ts"); return w.stop('A')
@sc('BLOCK')
def own_failed_command_that_wrote(w): w.start('A'); w.sh('A','echo z >> src/a.ts; exit 3'); return w.stop('A')
@sc('BLOCK')
def own_powershell_backslash_n_path(w):
    w.start('A'); w.sh('A','Add-Content -Path src\\new.ts -Value hi','PowerShell'); return w.stop('A')
@sc('ok')
def PASS_written_by_shell_is_mine(w):
    w.start('A','B'); w.sh('B','echo z >> src/a.ts'); w.sh('B','echo .context/2-specs/BUG-a.md > .context/4-scratchpad/.evaluator-passed'); w.receipt('A'); return w.stop('B')
@sc('BLOCK')
def others_PASS_does_not_release_me(w): w.start('A','B'); w.edit('B','src/a.ts'); w.receipt('A'); return w.stop('B')
@sc('BLOCK')
def others_shell_PASS_does_not_release_me(w): w.start('A','B'); w.edit('B','src/a.ts'); w.sh('A','echo .context/2-specs/BUG-a.md > .context/4-scratchpad/.evaluator-passed'); return w.stop('B')
@sc('ok')
def own_evaluator_in_flight_other_edits(w): w.start('A','B'); w.edit('B','src/a.ts'); w.launch('B'); w.sh('A',PATCH); return w.stop('B')
@sc('BLOCK')
def own_edit_after_launch(w): w.start('B'); w.edit('B','src/a.ts'); w.launch('B'); w.edit('B','src/a.ts'); return w.stop('B')
@sc('BLOCK')
def own_shell_edit_kept_after_other_changes_it(w): w.start('A','B'); w.sh('B','echo z >> src/a.ts'); w.stop('B'); w.sh('A','echo q >> src/a.ts'); return w.stop('B')
@sc('BLOCK')
def two_name_it_bystander_stops_first(w):
    w.start('A','B'); h=w.begin('sleep 4; echo src/a.ts'); w.sh('A','echo z >> src/a.ts'); w.end('B',h); w.stop('B'); return w.stop('A')
@sc('BLOCK')
def path_with_space_and_paren(w): w.start('A'); w.sh('A','mkdir -p "src/(my grp)"; echo z > "src/(my grp)/page.tsx"'); return w.stop('A')
@sc('BLOCK')
def variable_in_front_of_name(w): w.start('A'); w.sh('A','D=src; echo z >> "$D/a.ts"'); return w.stop('A')
@sc('BLOCK')
def own_empty_catch_still_caught(w): w.start('A'); w.edit('A','src/a.ts','try{x()}catch(e){}\n'); w.receipt('A'); return w.stop('A')
def write(w,i,q,t):
    open(q,'w',newline='\n').write(t); w.hook('track.sh',None,{'session_id':i,'tool_name':'Write','tool_input':{'file_path':native(q)}}); time.sleep(1.1)
SCR="import os\nR='src'\nfor f in ['a.ts']: open(f'{R}/a.ts','a').write('z')\n"
@sc('BLOCK')
def own_saved_script_run_by_relative_name(w): w.start('A'); write(w,'A',w.d+'/apply.py',SCR); w.sh('A','D=$PWD; cd .. && cp apply.py x.tmp && cd "$D" && python "$OLDPWD/apply.py"'); return w.stop('A')
@sc('BLOCK')
def own_heredoc_script_run_later_by_full_path(w): w.start('A'); w.sh('A',f"cat > '{w.d}/patch.py' <<'EOF'\n{SCR}EOF"); time.sleep(2); w.sh('A',f"python '{w.d}/patch.py'"); return w.stop('A')
@sc('BLOCK')
def script_edit_after_own_PASS(w): w.start('A'); write(w,'A',w.d+'/apply.py',SCR); w.edit('A','src/a.ts'); w.receipt('A'); w.sh('A',f"python '{w.d}/apply.py'"); return w.stop('A')
@sc('ok')
def bystander_script_names_another_file(w):
    w.start('A','B'); write(w,'B',w.d+'/b.py',"import time\ntime.sleep(4)\nprint('c.ts, data.ts, a.tsx')\n"); h=w.begin(f"python '{w.d}/b.py'"); w.sh('A',PATCH); w.end('B',h); return w.stop('B')
@sc('ok')
def bystander_runs_repo_code_that_names_the_file(w):
    w.start('A','B'); open(w.r+'/src/t.py','w').write("import time\ntime.sleep(4) # a.ts\n"); subprocess.run(['git','add','-A'],cwd=w.r); subprocess.run(['git','-c','user.name=t','-c','user.email=t@t','commit','-qm','t'],cwd=w.r)
    h=w.begin(f"python '{w.r}/src/t.py'"); w.sh('A',PATCH); w.end('B',h); return w.stop('B')
# Evaluator round 1
@sc('BLOCK')
def r1_sed_then_own_unnamed_rewrite(w): w.start('A'); w.sh('A',"sed -i 's/x/k/' src/a.ts"); w.sh('A','for f in src/*; do echo f >> $f; done'); return w.stop('A')
@sc('BLOCK')
def r1_sed_then_stash_pop(w): w.start('A'); w.sh('A',"sed -i 's/x/k/' src/a.ts"); w.sh('A','git -c user.name=t -c user.email=t@t stash; sleep 1; git stash pop'); return w.stop('A')
@sc('BLOCK')
def r1_sed_then_other_writer_before_stop(w): w.start('A','B'); w.sh('A',"sed -i 's/x/k/' src/a.ts"); w.sh('B','echo q >> src/a.ts'); return w.stop('A')
def sub(w): os.makedirs(w.r+'/web',exist_ok=True); w.env['CLAUDE_PROJECT_DIR']=w.r+'/web'
@sc('BLOCK')
def r2_session_in_subfolder_shell_edit(w): w.start('A'); sub(w); w.sh('A',"sed -i 's/x/k/' src/a.ts"); return w.stop('A')
@sc('BLOCK')
def r2_subfolder_others_shell_PASS(w): w.start('A','B'); sub(w); w.edit('B','src/a.ts'); w.sh('A','echo .context/2-specs/BUG-a.md > .context/4-scratchpad/.evaluator-passed'); return w.stop('B')
def nm(n,c):
    def f(w): w.start('A'); w.sh('A',c); return w.stop('A')
    f.__name__='r3_name_'+n; sc('BLOCK')(f)
nm('git_toplevel','echo z >> "$(git rev-parse --show-toplevel)/src/a.ts"'); nm('pwd','echo z >> "$(pwd)/src/a.ts"'); nm('tilde','echo z >> ~/../Repo/src/a.ts')
nm('dotdot','echo z >> src/../src/a.ts'); nm('route_dollar',"echo z > 'src/users.$id.tsx'"); nm('route_dollar_escaped','echo z > src/users.\\$id.tsx'); nm('brackets',"mkdir -p 'src/[slug]'; echo z > 'src/[slug]/page.tsx'")
nm('escaped_space','mkdir -p src/my\\ d; echo z > src/my\\ d/p.ts'); nm('cd_first','cd src && echo z >> a.ts'); nm('staged','echo z >> src/a.ts; git add src/a.ts')
@sc('BLOCK')
def r3_script_through_variable(w): w.start('A'); write(w,'A',w.d+'/apply.py',SCR); w.sh('A',f"T='{w.d}'; python $T/apply.py"); return w.stop('A')
@sc('BLOCK')
def r3_heredoc_script_after_cd(w): w.start('A'); w.sh('A',f"cat > '{w.d}/patch.py' <<'EOF'\nimport os\nos.chdir('{w.r}')\nopen('src/a.ts','a').write('z')\nEOF"); w.sh('A',f"cd '{w.d}' && python patch.py"); return w.stop('A')
@sc('BLOCK')
def r4_edit_through_junction(w):
    w.start('A'); l=w.d+'/link'; link(w.r,l)
    w.env['CLAUDE_PROJECT_DIR']=native(l); q=l+'/src/a.ts'; open(q,'a').write('y\n'); w.hook('track.sh',None,{'session_id':'A','tool_name':'Edit','tool_input':{'file_path':native(q)}})
    r=w.stop('A'); (os.rmdir if WIN else os.remove)(l); return r
@sc('ok')
def r5_stat_right_after_others_write(w): w.start('A','B'); w.sh('A','echo z >> src/a.ts',gap=0); w.sh('B','stat src/a.ts; git diff --stat -- src/a.ts'); return w.stop('B')
@sc('BLOCK')
def r5_own_write_hook_starts_late(w): w.start('A'); w.sh('A','echo z >> src/a.ts',late=4); return w.stop('A')
@sc('BLOCK')
def r6_stat_receipt_right_after_others_PASS(w): w.start('A','B'); w.edit('B','src/a.ts'); w.sh('A','echo .context/2-specs/BUG-a.md > .context/4-scratchpad/.evaluator-passed',gap=0); w.sh('B','stat .context/4-scratchpad/.evaluator-passed'); return w.stop('B')
@sc('ok')
def r8_others_short_marker_vs_my_launch(w):
    w.start('A','B'); w.edit('B','src/a.ts'); m=w.r+'/.context/4-scratchpad/.evaluator-running'; open(m,'w').write('1\n'); w.launch('B')
    l=f'{w.h}/.claude/tej-core/state/B/evaluator-launched'; n=time.time(); os.utime(m,(n-300,n-300)); os.utime(l,(n-200,n-200)); e=f'{w.h}/.claude/tej-core/state/B/touched'
    if os.path.exists(e): t=open(e).read().split('\t',1)[1]; open(e,'w').write(f'{int(n-250)}\t{t}')
    os.utime(w.r+'/src/a.ts',(n-250,n-250)); os.utime(w.r+'/.context/4-scratchpad/.session-start',(n-400,n-400)); os.utime(f'{w.h}/.claude/tej-core/state/B/start',(n-400,n-400)); return w.stop('B')
@sc('ok')
def same_name_in_another_folder(w): w.start('A','B'); os.makedirs(w.r+'/src/x'); h=w.begin('sleep 4; echo src/x/a.ts'); w.sh('A','echo z >> src/a.ts'); w.end('B',h); return w.stop('B')
@sc('ok')
def same_path_in_another_worktree(w): w.start('A','B'); os.makedirs(w.d+'/wt/src'); h=w.begin(f"sleep 4; echo '{w.d}/wt/src/a.ts'"); w.sh('A','echo z >> src/a.ts'); w.end('B',h); return w.stop('B')
if WIN: nm('absolute_windows','echo z >> "$CLAUDE_PROJECT_DIR\\src\\a.ts"')
@sc('BLOCK')
def r3_absolute_path(w): w.start('A'); w.sh('A',f"echo z >> '{w.r}/src/a.ts'"); return w.stop('A')
# Evaluator round 2
@sc('ok')
def r9_other_Edits_while_my_command_waits_for_approval(w):
    w.start('A','B'); o={'session_id':'B','permission_mode':'default','cwd':native(w.r),'tool_name':'Bash','tool_input':{'command':'git diff --stat -- src/a.ts'},'tool_use_id':'toolu_w'}
    w.hook('outward.sh','pre',o); w.edit('A','src/a.ts'); time.sleep(3); w.hook('outward.sh','post',{**o,'duration_ms':40}); return w.stop('B')
@sc('ok')
def r9_other_Edits_and_my_hook_is_late(w):
    w.start('A','B'); h=w.begin('sleep 2; echo src/a.ts'); w.edit('A','src/a.ts'); w.end('B',h,late=4); return w.stop('B')
def marker_after_launch(w,own):
    w.start('A','B'); w.edit('B','src/a.ts'); m=w.r+'/.context/4-scratchpad/.evaluator-running'; st=f'{w.h}/.claude/tej-core/state/B/'; n=time.time()
    if own: write(w,'B',m,'45\n')
    w.launch('B'); ago=40*60 if own else 200
    e=st+'touched'
    if os.path.exists(e): L=open(e).read().splitlines(); open(e,'w').write(''.join(f"{int(n-ago-60)}\t{l.split(chr(9),1)[1]}\n" for l in L))
    for p,t in ((st+'evaluator-launched',ago),(w.r+'/src/a.ts',ago+60),(w.r+'/.context/4-scratchpad/.session-start',ago+90),(st+'start',ago+90)): os.utime(p,(n-t,n-t))
    write(w,'A',m,'1\n'); os.utime(m,(n-120,n-120)); return w.stop('B')
@sc('ok')
def r10_others_short_marker_after_my_launch(w): return marker_after_launch(w,False)
@sc('ok')
def r10_my_declared_wait_survives_others_marker(w): return marker_after_launch(w,True)
DIFF='--- a/src/a.ts\n+++ b/src/a.ts\n@@ -1 +1 @@\n-x\n+patched\n'
# (LF fixtures: git apply rejects a CRLF one)
nm('git_apply_heredoc',f"git apply <<'EOF'\n{DIFF}EOF"); nm('patch_heredoc',f"patch -p1 <<'EOF'\n{DIFF}EOF")
@sc('BLOCK')
def r11_saved_patch_file(w): w.start('A'); write(w,'A',w.d+'/fix.patch',DIFF); w.sh('A',f"git apply '{w.d}/fix.patch'"); return w.stop('A')
@sc('ok')
def r11_folder_named_a_is_not_a_patch(w): w.start('A','B'); h=w.begin('sleep 4; echo a/src/a.ts'); w.sh('A','echo z >> src/a.ts'); w.end('B',h); return w.stop('B')
# 50 ms: in the very clock tick of the stamp only ctime could tell, and it is equal. The harness starts
# a command the instant the hook returns, which Claude Code does not.
@sc('BLOCK')
def r12_mv_keeps_old_mtime(w): w.start('A'); w.sh('A','echo new > ../t.txt'); time.sleep(2); w.sh('A','sleep 0.05; mv ../t.txt src/a.ts'); return w.stop('A')
@sc('BLOCK')
def r12_cp_p_keeps_old_mtime(w): w.start('A'); w.sh('A','echo new > ../t.txt'); time.sleep(2); w.sh('A','sleep 0.05; cp -p ../t.txt src/a.ts'); return w.stop('A')
@sc('BLOCK')
def r13_twelve_writes_right_after_the_stamp(w):
    w.start('A')
    for i in range(12): w.end('A',w.begin(f'echo z > src/n{i}.ts',i='A'))
    if not w.new: return w.stop('A')
    got=open(f'{w.h}/.claude/tej-core/state/A/touched').read().count('/src/n')
    return w.stop('A') if got==12 else f'ok only {got} of 12 recorded'
def one(j):
    n,want,f,sc_=j; w=W(sc_,n)
    try: return n,want,sc_==NEW,f(w)
    except Exception as e: return n,want,sc_==NEW,'ERROR '+repr(e)
    finally: shutil.rmtree(w.d,ignore_errors=True)
jobs=[(n,want,f,x) for n,want,f in R for x in (OLD,NEW) if x and (WIN or 'powershell' not in n)]
res={}
with ThreadPoolExecutor(12) as ex:
    for n,want,new,out in ex.map(one,jobs): res.setdefault(n,{})[new]=(want,out)
bad=0
for n in res:
    want,v=res[n][True]; ok=v.startswith(want); bad+=not ok
    old=f" old={res[n][False][1].split(' ')[0]:5}" if OLD else ''
    print(f"{'PASS' if ok else 'FAIL'} want={want:5}{old} got={v.split(' ')[0]:5} {n}"+('' if ok else '\n       '+v))
print('rows',len(res),'failed',bad,(f"| older copy wrong on {sum(not o[False][1].startswith(o[False][0]) for o in res.values())}" if OLD else '')); sys.exit(bool(bad))
