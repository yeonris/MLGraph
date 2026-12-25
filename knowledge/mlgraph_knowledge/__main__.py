from .cli import main

if __name__ == "__main__":  # 실험을 여러 프로세스로 돌리므로 이 보호문이 필요하다
    raise SystemExit(main())
