import os
import tempfile


_测试数据目录 = tempfile.mkdtemp(prefix="buslatch-test-")
os.environ["数据目录"] = _测试数据目录
os.environ["预置目录"] = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "fixtures"
)
