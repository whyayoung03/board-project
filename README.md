# 클라우드 네이티브 게시판 — 따라하기 가이드

Python(Flask) 백엔드 + nginx 프론트엔드 + PostgreSQL을 쿠버네티스에 올리고,
**GitHub Actions(CI) + ArgoCD(CD)** 로 자동 배포하는 프로젝트입니다.

```
[브라우저] → NodePort 30080 → [frontend (nginx)] → /api → [backend (Flask)] → [DB (PostgreSQL + PV)]

[코드 push] → [GitHub Actions: 이미지 빌드 → Docker Hub] → [k8s yaml 태그 변경 커밋] → [ArgoCD 감지 → 자동 배포]
```

## 폴더 구조
```
board-project/
├── backend/          # Flask API (CRUD)
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/         # 게시판 화면
│   ├── index.html
│   ├── nginx.conf    # /api 요청을 백엔드로 전달
│   └── Dockerfile
├── k8s/              # ArgoCD가 감시하는 폴더
│   ├── db.yaml       # PV, PVC, DB Deployment, Service
│   ├── backend.yaml  # 백엔드 Deployment, Service(ClusterIP)
│   └── frontend.yaml # 프론트 Deployment, Service(NodePort 30080)
├── argocd/
│   └── application.yaml  # (선택) ArgoCD 앱을 파일로 만들 때
└── .github/workflows/
    └── ci.yaml       # main push → 이미지 빌드 & push → yaml 태그 갱신
```

---

## STEP 1. Docker Hub 준비 (5분)
1. https://hub.docker.com 가입 (이미 있으면 로그인)
2. 오른쪽 위 프로필 → **Account settings → Personal access tokens → Generate new token**
   - 이름: `github-actions`, 권한: **Read & Write**
   - 나온 토큰을 메모장에 복사해두기 (한 번만 보여줌!)

## STEP 2. GitHub 레포 만들고 파일 올리기 (10분)
1. GitHub → **New repository**
   - 이름: `board-project`
   - **Public** 선택 (ArgoCD가 비밀번호 없이 읽을 수 있게)
   - README 체크 **하지 않기** → Create
2. 만들어진 빈 레포 화면에서 **uploading an existing file** 클릭
3. 압축 푼 `board-project` 폴더 **안의 내용물 전부**를 드래그해서 올리기 → **Commit changes**
4. ⚠️ 확인: 레포에 `.github/workflows/ci.yaml` 이 보이나요?
   - 맥에서는 `.github` 폴더가 숨김이라 안 올라갈 수 있어요.
   - 없으면: **Add file → Create new file** → 파일 이름 칸에 `.github/workflows/ci.yaml` 입력
     → `ci.yaml` 내용 복사해서 붙여넣기 → Commit

## STEP 3. 이미지 이름 바꾸기 (2분)
GitHub 웹에서 연필(✏️) 아이콘으로 아래 두 파일을 수정합니다.
- `k8s/backend.yaml` : `DOCKERHUB_ID` → **본인 Docker Hub 아이디**
- `k8s/frontend.yaml` : `DOCKERHUB_ID` → **본인 Docker Hub 아이디**

## STEP 4. GitHub Secrets 등록 (3분)
레포 → **Settings → Secrets and variables → Actions → New repository secret**

| Name | Secret |
|---|---|
| `DOCKERHUB_USERNAME` | Docker Hub 아이디 |
| `DOCKERHUB_TOKEN` | STEP 1에서 복사한 토큰 |

## STEP 5. CI 처음 실행 (5분 대기)
1. 레포 → **Actions** 탭 → 왼쪽 `CI - build and push images` → **Run workflow** → Run
2. 초록색 ✅ 가 뜰 때까지 기다리기 (3~6분)
3. 확인할 것
   - Docker Hub에 `board-backend`, `board-frontend` 이미지가 생겼는지
   - 레포의 `k8s/backend.yaml` 이 `아이디/board-backend:abc1234` 처럼 태그가 바뀌었는지
     (커밋 목록에 `deploy: image tag ...` 커밋이 생김)

> ❌ 빨간불이면: 실패한 단계를 클릭해서 로그 확인. 대부분 Secrets 이름 오타이거나
> 마지막 단계 push 실패면 **Settings → Actions → General → Workflow permissions → Read and write permissions** 체크.

## STEP 6. VM(ubuntu-server01)에서 ArgoCD로 배포 (10분)
VM 터미널에서:

```bash
# 0) 노드/ArgoCD 상태 확인
kubectl get nodes
kubectl get pods -n argocd        # 11주차에 설치했다면 Running 이어야 함
```

ArgoCD가 없으면 설치:
```bash
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl patch svc argocd-server -n argocd -p '{"spec": {"type": "NodePort"}}'
kubectl get svc argocd-server -n argocd          # 443:3xxxx 의 3xxxx 포트 확인
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
```
브라우저에서 `https://VM_IP:3xxxx` 접속 → `admin` / 위 비밀번호로 로그인

**ArgoCD 화면에서 앱 만들기 (11주차 실습과 동일)**
- **+ NEW APP**
- Application Name: `board` / Project: `default`
- SYNC POLICY: **Automatic** (Prune, Self Heal 체크)
- Repository URL: `https://github.com/본인아이디/board-project.git`
- Revision: `HEAD` / Path: **`k8s`**
- Cluster URL: `https://kubernetes.default.svc` / Namespace: `default`
- **CREATE**

배포 확인:
```bash
kubectl get pods,svc,deploy,pv,pvc
```
pod 5개(db 1, backend 2, frontend 2)가 모두 `Running` 이면 성공!

## STEP 7. 게시판 접속 (= 70점 완료)
브라우저에서 **`http://VM_IP:30080`**
- VM IP 확인: VM에서 `hostname -I`
- 글 작성 → 목록 확인 → 수정 → 삭제 해보기

DB에 진짜 저장됐는지 확인:
```bash
kubectl exec -it deploy/board-db -- psql -U board -d board -c "SELECT * FROM posts;"
```

## STEP 8. CI/CD 동작 확인 (= +30점, 시연 핵심!)
1. GitHub 웹에서 `frontend/index.html` 열고 ✏️ 수정
2. `버전 v1` → `버전 v2` 로 바꾸고 Commit
3. **Actions** 탭에서 빌드 진행 → ✅
4. ArgoCD 화면에서 `board` 앱이 새 커밋으로 Sync 되는 것 확인
   (ArgoCD는 약 3분마다 확인함. 빨리 하려면 앱 화면에서 **REFRESH** 클릭)
5. `kubectl get pods` → frontend 파드가 새로 만들어진 것(AGE 짧음) 확인
6. 브라우저 새로고침 → **버전 v2** 로 바뀌어 있으면 성공 🎉

---

## 🎬 시연 영상 대본 (5분 이내)
| 시간 | 화면 | 말할 내용 |
|---|---|---|
| 0:00~0:30 | 아키텍처 그림 | "프론트(nginx), 백엔드(Flask), DB(PostgreSQL)를 각각 다른 Deployment로 분리했고, GitHub Actions와 ArgoCD로 CI/CD를 구성했습니다." |
| 0:30~1:00 | 터미널 `kubectl get pods,svc,deploy,pv,pvc` | "파드 5개가 실행 중이고, 프론트는 NodePort 30080으로 외부에 노출, 백엔드와 DB는 ClusterIP로 내부에서만 접근합니다. DB 데이터는 PV/PVC로 유지됩니다." |
| 1:00~2:15 | 브라우저 게시판 | 글 작성 → 목록 → 수정 → 삭제 (CRUD) |
| 2:15~2:45 | 터미널 `psql ... SELECT * FROM posts;` | "실제 DB에 저장된 것을 확인합니다." |
| 2:45~4:30 | GitHub → Actions → ArgoCD → 브라우저 | v1→v2 수정 커밋 → Actions 빌드 성공 → yaml 태그 자동 변경 커밋 → ArgoCD Sync → 새 파드 → 화면 v2 |
| 4:30~5:00 | ArgoCD 앱 트리 화면 | "코드만 push하면 빌드부터 배포까지 자동으로 이루어집니다. 감사합니다." |

> 팁: Actions 빌드가 3~6분 걸리므로 영상에서는 **기다리는 부분을 잘라서 편집**하세요 (CapCut 등).

## 📄 보고서(PDF) 목차
1. 프로젝트 개요 — 목표, 선택한 추가 기능(CI/CD)
2. 아키텍처 — 위의 그림 2개 (서비스 구조, CI/CD 흐름)
3. 사용 기술 — Python 3.12/Flask/gunicorn, nginx, PostgreSQL 16, Kubernetes(kubeadm 단일 노드), GitHub Actions, Docker Hub, ArgoCD
4. Dockerfile 설명 — backend/frontend 각 줄 설명 (파일 안 주석 참고)
5. Kubernetes 구성 — Deployment/Service/PV/PVC 표, NodePort vs ClusterIP 이유
6. CI/CD 파이프라인 — ci.yaml 단계 설명, ArgoCD 설정 캡처, 동작 결과 캡처
7. 실행 결과 — CRUD 캡처, kubectl 결과, DB 조회 결과
8. 제한사항
   - 단일 노드 클러스터라 노드 장애 시 서비스 전체 중단 (고가용성 X)
   - DB 비밀번호를 yaml에 평문으로 작성 (실서비스라면 Secret / 외부 비밀 관리 필요)
   - hostPath PV라 해당 노드에서만 데이터 유지, 백업 없음
   - DB는 1개 replica (이중화 X)
   - 로그인/권한 기능 없음, HTTPS 미적용
   - 로컬 VM이라 외부 인터넷에서 접속 불가
9. 느낀 점

---

## 🛠 문제 해결
| 증상 | 해결 |
|---|---|
| 파드가 계속 `Pending` | 단일 노드라 마스터에 파드가 안 올라가는 경우: `kubectl taint nodes --all node-role.kubernetes.io/control-plane-` |
| `ImagePullBackOff` | Docker Hub 이미지가 Public인지, yaml의 아이디가 맞는지 확인 |
| `exec format error` / `CrashLoopBackOff` 바로 발생 | CPU 종류 문제. ci.yaml은 amd64/arm64 둘 다 빌드하므로 Actions가 성공했는지 다시 확인 |
| PVC가 `Pending` | `kubectl describe pvc board-db-pvc` 확인. PV와 storageClassName이 같은지 확인 |
| 백엔드 `CrashLoopBackOff` | `kubectl logs deploy/board-backend` → DB 연결 대기 중이면 1분 정도 기다리기 |
| 화면은 뜨는데 글이 안 보임/등록 안 됨 | `kubectl logs deploy/board-frontend`, `kubectl get svc board-backend` 확인 |
| ArgoCD가 `OutOfSync` 그대로 | 앱 화면에서 REFRESH → SYNC 클릭 |
| DB 완전 초기화하고 싶을 때 | ArgoCD 앱 삭제 후 VM에서 `sudo rm -rf /data/board-db` |
