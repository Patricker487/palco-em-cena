package br.com.palcoemcena.mobile;

import android.content.Context;
import android.net.nsd.NsdManager;
import android.net.nsd.NsdServiceInfo;

import java.io.IOException;
import java.net.Inet6Address;
import java.net.InetAddress;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;

final class LanServerDiscovery {
    private static final String SERVICE_TYPE = "_palcoemcena._tcp.";
    private static final long DISCOVERY_TIMEOUT_SECONDS = 8;

    private final NsdManager manager;

    LanServerDiscovery(Context context) {
        manager = (NsdManager) context.getApplicationContext()
                .getSystemService(Context.NSD_SERVICE);
        if (manager == null) {
            throw new IllegalStateException("A descoberta de serviços de rede não está disponível.");
        }
    }

    String findServer() throws IOException {
        CountDownLatch resolved = new CountDownLatch(1);
        AtomicReference<String> endpoint = new AtomicReference<>();
        AtomicReference<String> errorMessage = new AtomicReference<>();
        AtomicBoolean resolving = new AtomicBoolean(false);
        NsdManager.DiscoveryListener listener = new NsdManager.DiscoveryListener() {
            @Override
            public void onDiscoveryStarted(String serviceType) {
            }

            @Override
            public void onServiceFound(NsdServiceInfo service) {
                if (!SERVICE_TYPE.equalsIgnoreCase(service.getServiceType())
                        || !resolving.compareAndSet(false, true)) {
                    return;
                }

                try {
                    manager.resolveService(service, new NsdManager.ResolveListener() {
                        @Override
                        public void onResolveFailed(NsdServiceInfo serviceInfo, int errorCode) {
                            resolving.set(false);
                            errorMessage.set(
                                    "Não foi possível resolver o endereço do servidor encontrado."
                            );
                        }

                        @Override
                        public void onServiceResolved(NsdServiceInfo serviceInfo) {
                            try {
                                InetAddress address = serviceInfo.getHost();
                                if (address == null || serviceInfo.getPort() < 1) {
                                    errorMessage.set(
                                            "O servidor anunciado não tem um endereço válido."
                                    );
                                    return;
                                }

                                String host = address.getHostAddress();
                                if (address instanceof Inet6Address) {
                                    int zone = host.indexOf('%');
                                    if (zone >= 0) {
                                        host = host.substring(0, zone);
                                    }
                                    host = "[" + host + "]";
                                }
                                endpoint.set(ApiClient.normalizeBaseUrl(
                                        "http://" + host + ":" + serviceInfo.getPort()
                                ));
                            } catch (IllegalArgumentException error) {
                                errorMessage.set("O endereço anunciado pelo servidor é inválido.");
                            } finally {
                                resolved.countDown();
                            }
                        }
                    });
                } catch (IllegalArgumentException error) {
                    resolving.set(false);
                    errorMessage.set("Não foi possível resolver o endereço do servidor encontrado.");
                }
            }

            @Override
            public void onServiceLost(NsdServiceInfo service) {
            }

            @Override
            public void onDiscoveryStopped(String serviceType) {
            }

            @Override
            public void onStartDiscoveryFailed(String serviceType, int errorCode) {
                errorMessage.set("Não foi possível iniciar a descoberta na rede local (código "
                        + errorCode + ").");
                resolved.countDown();
            }

            @Override
            public void onStopDiscoveryFailed(String serviceType, int errorCode) {
                errorMessage.set("Não foi possível encerrar a descoberta na rede local (código "
                        + errorCode + ").");
            }
        };

        boolean discoveryRequested = false;
        try {
            manager.discoverServices(
                    SERVICE_TYPE,
                    NsdManager.PROTOCOL_DNS_SD,
                    listener
            );
            discoveryRequested = true;
        } catch (IllegalArgumentException error) {
            throw new IOException("Não foi possível iniciar a descoberta na rede local.", error);
        }

        try {
            if (!resolved.await(DISCOVERY_TIMEOUT_SECONDS, TimeUnit.SECONDS)) {
                throw new IOException(
                        "Não encontrei o servidor na rede local. Confira se o servidor está ligado "
                                + "e se o celular e o computador estão na mesma rede Wi-Fi."
                );
            }
        } catch (InterruptedException error) {
            Thread.currentThread().interrupt();
            throw new IOException("A descoberta do servidor foi interrompida.", error);
        } finally {
            if (discoveryRequested) {
                try {
                    manager.stopServiceDiscovery(listener);
                } catch (IllegalArgumentException error) {
                    if (endpoint.get() == null && errorMessage.get() == null) {
                        errorMessage.set("Não foi possível encerrar a descoberta na rede local.");
                    }
                }
            }
        }

        String discovered = endpoint.get();
        if (discovered != null) {
            return discovered;
        }
        String message = errorMessage.get();
        if (message == null || message.isEmpty()) {
            message = "Não encontrei um servidor Palco em Cena na rede local.";
        }
        throw new IOException(message);
    }
}
