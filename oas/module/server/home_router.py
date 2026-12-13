# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
import json
import os
import sys
from fastapi import APIRouter, Body, HTTPException
from pathlib import Path

from module.config.utils import write_file
from module.logger import logger
from module.ocr.rpc import shutdown_ocr_server
from module.server.main_manager import MainManager, mm
from module.server.script_process import ScriptState
from module.server.updater import Updater
from module.server.i18n import I18n

home_app = APIRouter(
    prefix="/home",
    tags=["home"],
)


@home_app.get('/test')
async def home_test():
    return {'message': 'test'}


#  gcc -Wall -pedantic -shared -fPIC -o group_work.so group_work.c -lwiringPi
@home_app.get('/home_menu')
async def home_menu():
    return {'Home': [], 'Updater': [], 'Tool': []}


@home_app.post('/notify_test')
async def notify_test(setting: str, title: str, content: str):
    from module.notify.notify import Notifier
    try:
        notifier = Notifier(setting, True)
        if notifier.push(title=title, content=content):
            del notifier
            return True
        else:
            del notifier
            return False
    except Exception as e:
        logger.exception(e)
        return str(e)


@home_app.get('/kill_server')
async def kill_server():
    shutdown_ocr_server()
    MainManager.signal_kill_server = True
    return 'success'


@home_app.get('/update_info')
async def update_info():
    try:
        updater = Updater()
        result = {'is_update': updater.check_update(),
                  'branch': updater.current_branch(),
                  'current_commit': updater.current_commit(),
                  'latest_commit': updater.latest_commit(),
                  'commit': updater.get_commit(n=15),
                  }
        return result
    except Exception as e:
        logger.error(e)
        return None


@home_app.get('/execute_update')
async def execute_update():
    # 下拉仓库 -> 关闭所有脚本进程 -> 最后重启 OAS
    try:
        updater = Updater()
        updater.execute_pull()
    except Exception as e:
        logger.error(e)
    return '手动更新将会立即结束运行中的脚本服务, 最后你还需重启 OAS'


@home_app.put('/chinese_translate')
async def chinese_translate(data: dict = Body(...)):
    try:
        I18n.save_zh_cn(data)
    except Exception as e:
        logger.error(e)
    return True


@home_app.get('/additional_translate')
async def additional_translate() -> dict:
    try:
        data = I18n.load_additions()
        return data
    except Exception as e:
        logger.error(e)
    return {}


@home_app.get('/export_diagnostic')
async def export_diagnostic(config_name: str = ''):
    from module.server.diagnostic import build_diagnostic_zip
    try:
        zip_path = build_diagnostic_zip(config_name)
        return {'success': True, 'path': str(zip_path)}
    except Exception as e:
        logger.exception(e)
        return {'success': False, 'path': '', 'error': str(e)}


@home_app.get('/i18n')
async def get_i18n() -> dict:
    try:
        base_zh = I18n.load_zh_cn()
        additions = I18n.load_additions()
        merged_zh = {**base_zh, **additions.get('zh-CN', {})}
        return {
            'zh-CN': merged_zh,
            'en-US': additions.get('en-US', {}),
        }
    except Exception as e:
        logger.error(e)
        return {'zh-CN': {}, 'en-US': {}}


@home_app.get('/server_info')
async def get_server_info() -> dict:
    work_dir = Path.cwd().resolve()
    running_scripts = [
        name for name, sp in mm.script_process.items()
        if sp.state == ScriptState.RUNNING
    ]
    return {
        'work_dir': str(work_dir),
        'config_dir': str(work_dir / 'config'),
        'log_dir': str(work_dir / 'log'),
        'python_version': f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}',
        'desktop_mode': os.environ.get('OAS_DESKTOP_MODE') == '1',
        'running_scripts': running_scripts,
        'total_scripts': len(mm.all_script_files()),
    }


@home_app.post('/open_path')
async def open_local_path(target: str = 'work') -> dict:
    work_dir = Path.cwd().resolve()
    preset = {
        'work': work_dir,
        'config': work_dir / 'config',
        'log': work_dir / 'log',
    }
    raw_path = preset.get(target, Path(target))
    resolved = raw_path.resolve()
    try:
        resolved.relative_to(work_dir)
    except ValueError:
        raise HTTPException(status_code=403, detail='Path outside OAS workspace is not allowed')
    if not resolved.exists():
        raise HTTPException(status_code=404, detail=f'Path not found: {resolved}')
    open_target = resolved.parent if resolved.is_file() else resolved
    if sys.platform.startswith('win'):
        os.startfile(str(open_target))
    return {'success': True, 'path': str(open_target)}
