.PHONY: bootstrap check build clean profiles profile-show profile-install kernel kernel-config kernel-clean

bootstrap:
	sudo bash scripts/bootstrap-host.sh

check:
	bash scripts/check.sh

build: check
	bash scripts/build.sh

# Kernel Peppery (kernel.org 6.18 LTS, sem patches Ubuntu)
kernel:
	bash scripts/build-kernel.sh all

kernel-config:
	bash scripts/build-kernel.sh config

kernel-clean:
	rm -rf build/kernel

profiles:
	bash scripts/peppery-profile.sh list

profile-show:
	@test -n "$(PROFILE)" || (echo "Uso: make profile-show PROFILE=forensics" && exit 1)
	bash scripts/peppery-profile.sh show "$(PROFILE)"

profile-install:
	@test -n "$(PROFILE)" || (echo "Uso: make profile-install PROFILE=forensics" && exit 1)
	sudo bash scripts/peppery-profile.sh install "$(PROFILE)"

clean:
	rm -rf build
