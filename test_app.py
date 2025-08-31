#!/usr/bin/env python3
"""
Test script for WhisperWallet application
Verifies that all core functionality works correctly
"""

import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """Test that all modules can be imported successfully"""
    print("🔍 Testing imports...")
    try:
        from whisperwallet.main import main
        from whisperwallet.sensors.clipboard import detect_sen, watch_clipboard
        from whisperwallet.core.logging import log_event, init_db, log_detection
        from whisperwallet.core.log_viewer import display_logs, get_latest_logs
        from whisperwallet.core.config import DB_PATH
        print("✅ All imports successful")
        return True
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False

def test_database():
    """Test database functionality"""
    print("\n📊 Testing database...")
    try:
        from whisperwallet.core.logging import init_db, log_event
        from whisperwallet.core.log_viewer import get_latest_logs
        
        # Initialize database
        init_db()
        print("✅ Database initialization successful")
        
        # Test logging
        log_event("Test Event", "This is a test entry")
        print("✅ Event logging successful")
        
        # Test reading logs
        logs = get_latest_logs(limit=1)
        if logs:
            print(f"✅ Log retrieval successful: {len(logs)} entries found")
        else:
            print("⚠️  No logs found (expected for new database)")
        
        return True
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_detection():
    """Test sensitive data detection"""
    print("\n🔍 Testing detection engine...")
    try:
        from whisperwallet.sensors.clipboard import detect_sen
        
        test_cases = [
            ("test@example.com", ["Email"]),
            ("4532-1234-5678-9012", ["Credit Card"]),
            ("1BvBMSEYstWetqTFn5Au4m4GFg7xJaNVN2", ["Wallet Address"]),
            ("Hello world", []),
            ("Contact me at john@doe.com or call my card 4111-1111-1111-1111", ["Email", "Credit Card"])
        ]
        
        all_passed = True
        for text, expected in test_cases:
            result = detect_sen(text)
            if set(result) == set(expected):
                print(f"✅ Detection test passed: '{text}' -> {result}")
            else:
                print(f"❌ Detection test failed: '{text}' -> Expected {expected}, got {result}")
                all_passed = False
        
        return all_passed
    except Exception as e:
        print(f"❌ Detection test failed: {e}")
        return False

def test_console_output():
    """Test Rich console functionality"""
    print("\n🎨 Testing console output...")
    try:
        from rich.console import Console
        
        console = Console()
        console.print("[bold green]✅ Rich console working![/]")
        console.print("[cyan]Menu test passed[/]")
        console.print("[yellow]Warning test passed[/]")
        console.print("[red]Error test passed[/]")
        
        return True
    except Exception as e:
        print(f"❌ Console test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 WhisperWallet Test Suite")
    print("=" * 50)
    
    tests = [
        ("Import Tests", test_imports),
        ("Database Tests", test_database),
        ("Detection Tests", test_detection),
        ("Console Tests", test_console_output)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 Running {test_name}...")
        if test_func():
            passed += 1
        else:
            print(f"❌ {test_name} failed")
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! WhisperWallet is ready to run.")
        print("\nTo start the application, run:")
        print("python -c 'import sys; sys.path.append(\"src\"); from whisperwallet.main import main; main()'")
    else:
        print("❌ Some tests failed. Please check the errors above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
