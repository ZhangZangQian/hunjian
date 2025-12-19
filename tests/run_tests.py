"""
测试运行器
运行所有单元测试并生成覆盖率报告
"""

import unittest
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def run_tests():
    """运行所有单元测试"""
    # 创建测试加载器
    loader = unittest.TestLoader()

    # 发现所有测试
    test_dir = Path(__file__).parent / "unit"
    suite = loader.discover(str(test_dir), pattern="test_*.py")

    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # 返回测试结果
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
