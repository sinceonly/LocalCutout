"""CPU-only beta: legacy auto requests never enable a GPU provider."""
import os

def thread_limit(model):
    if model!='birefnet-general-lite':return 2
    return min(4,max(2,(os.cpu_count() or 4)//4))

COMPUTE_MODES = {'auto', 'cpu'}


def create_session(model, mode, ort, factory):
    if mode not in COMPUTE_MODES:
        raise ValueError('Unsupported processing mode')
    options = ort.SessionOptions()
    options.enable_cpu_mem_arena = False
    options.enable_mem_pattern = False
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    options.intra_op_num_threads = thread_limit(model)
    options.inter_op_num_threads = 1
    options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    options.add_session_config_entry('session.intra_op.allow_spinning', '0')
    options.add_session_config_entry('session.inter_op.allow_spinning', '0')
    session = factory(model, sess_opts=options, providers=['CPUExecutionProvider'])
    if session.inner_session.get_providers() != ['CPUExecutionProvider']:
        raise RuntimeError('Unexpected device in CPU mode. Processing stopped.')
    session.inner_session.disable_fallback()
    return session, 'CPU', f'CPU · {options.intra_op_num_threads} threads · GPU off'
