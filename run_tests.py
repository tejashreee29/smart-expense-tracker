import unittest
import sys

# Add scratch path to path
sys.path.insert(0, '/Users/tejashreesuvarna/.gemini/antigravity/brain/d0eb063b-663d-4120-9a17-0d8a8c92a2c6/scratch')

from test_app import ExpenseTrackerTestCase

if __name__ == '__main__':
    suite = unittest.TestLoader().loadTestsFromTestCase(ExpenseTrackerTestCase)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
    else:
        sys.exit(0)
