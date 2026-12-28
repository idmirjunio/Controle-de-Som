// SPDX-License-Identifier: MIT
// Filtro inteligente do WirePlumber. Só o destino escolhido pode receber o áudio.
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <pipewire/impl.h>

struct filter {
    struct pw_main_loop *main;
    const char *serial;
    uint32_t target, playback;
    uint32_t links[4];
    unsigned connected, channels;
};

static void stop(void *data, int sig) {
    (void)sig;
    pw_main_loop_quit(data);
}

static void destroyed(void *data) {
    pw_main_loop_quit(data);
}

static const struct pw_impl_module_events module_events = {
    .version = PW_VERSION_IMPL_MODULE_EVENTS, .destroy = destroyed
};

// Só indicar que o EQ está disponível depois de confirmar a ligação ao destino.
static void global(void *data, uint32_t id, uint32_t permissions, const char *type,
                   uint32_t version, const struct spa_dict *props) {
    struct filter *f = data;
    (void)permissions;
    (void)version;
    if (!props || f->connected == f->channels) return;
    if (!strcmp(type, PW_TYPE_INTERFACE_Node)) {
        const char *serial = spa_dict_lookup(props, PW_KEY_OBJECT_SERIAL);
        const char *name = spa_dict_lookup(props, PW_KEY_NODE_NAME);
        if (serial && !strcmp(serial, f->serial)) f->target = id;
        if (name && !strcmp(name, "som31.dsp")) f->playback = id;
    } else if (!strcmp(type, PW_TYPE_INTERFACE_Link)) {
        const char *in = spa_dict_lookup(props, PW_KEY_LINK_INPUT_NODE);
        const char *out = spa_dict_lookup(props, PW_KEY_LINK_OUTPUT_NODE);
        if (in && out && strtoul(in, NULL, 10) == f->target && strtoul(out, NULL, 10) == f->playback) {
            f->links[f->connected++] = id;
            if (f->connected < f->channels) return;
            puts("ready");
            fflush(stdout);
        }
    }
}

// Se o destino ou uma das ligações desaparecer, retire o filtro do caminho
// dos aplicativos. O controlador pode religá-lo à saída que continuar válida.
static void global_remove(void *data, uint32_t id) {
    struct filter *f = data;
    if (id == f->target || id == f->playback) {
        pw_main_loop_quit(f->main);
        return;
    }
    for (unsigned i = 0; i < f->connected; i++)
        if (id == f->links[i]) {
            pw_main_loop_quit(f->main);
            return;
        }
}
static const struct pw_registry_events registry_events = {
    .version = PW_VERSION_REGISTRY_EVENTS, .global = global, .global_remove = global_remove
};

int main(int argc, char **argv) {
    if (argc != 3 || !*argv[1] || strspn(argv[1],"0123456789") != strlen(argv[1])) return 2;
    bool surround = !strcmp(argv[2], "3.1");
    bool aux = !strcmp(argv[2], "aux");
    if (!surround && !aux && strcmp(argv[2], "stereo")) return 2;
    const char *graph = surround ?
        "nodes=[{ type=ladspa name=eq plugin=som31 label=som31 }] "
        "inputs=[ \"eq:FL\" \"eq:FR\" \"eq:FC\" \"eq:LFE\" \"eq:RL\" \"eq:RR\" ] "
        "outputs=[ \"eq:Esquerda\" \"eq:Direita\" \"eq:Rosa1\" \"eq:Rosa2\" ]" :
        "nodes=[{ type=ladspa name=eq plugin=som31st label=verde }] "
        "inputs=[ \"eq:FL\" \"eq:FR\" ] outputs=[ \"eq:L\" \"eq:R\" ]";
    char args[2048];
    // O servidor Pulse só conclui a abertura de novos fluxos se o destino
    // for um Audio/Sink reconhecido. O lado de reprodução continua interno.
    int n = snprintf(args, sizeof args,
        "audio.rate=48000 media.name=Som31 filter.graph={ %s } "
        "capture.props={ node.name=som31.eq media.class=Audio/Sink "
        "node.description=\"Equalizador Som31\" node.virtual=true device.class=filter priority.session=-1 "
        "filter.smart=true filter.smart.target={ \"object.serial\":\"%s\" } "
        "channelmix.upmix=false audio.position=[ %s ] state.restore-props=false } "
        "playback.props={ node.name=som31.dsp media.class=Stream/Output/Audio/Internal "
        "node.passive=true node.dont-fallback=true state.restore-props=false "
        "stream.dont-remix=true audio.position=[ %s ] }",
        graph, argv[1], surround ? "FL FR FC LFE RL RR" : "FL FR",
        surround ? "FL FR FC LFE" : aux ? "AUX0 AUX1" : "FL FR");
    if (n < 0 || (size_t)n >= sizeof args) return 2;

    pw_init(&argc, &argv);
    struct filter f = { .main = pw_main_loop_new(NULL), .serial = argv[1],
                        .target = SPA_ID_INVALID, .playback = SPA_ID_INVALID,
                        .channels = surround ? 4 : 2 };
    if (!f.main) return 1;
    struct pw_loop *loop = pw_main_loop_get_loop(f.main);
    pw_loop_add_signal(loop, SIGINT, stop, f.main);
    pw_loop_add_signal(loop, SIGTERM, stop, f.main);
    struct pw_context *context = pw_context_new(loop, NULL, 0);
    if (!context) return 1;
    struct pw_core *core = pw_context_connect(context, NULL, 0);
    if (!core) return 1;
    struct pw_registry *registry = pw_core_get_registry(core, PW_VERSION_REGISTRY, 0);
    if (!registry) return 1;
    struct spa_hook events, listener;
    pw_registry_add_listener(registry, &events, &registry_events, &f);
    struct pw_impl_module *filter = pw_context_load_module(context, "libpipewire-module-filter-chain", args, NULL);
    if (!filter) {perror("Som31"); return 1;}
    pw_impl_module_add_listener(filter, &listener, &module_events, f.main);
    pw_main_loop_run(f.main);
    spa_hook_remove(&listener);
    pw_proxy_destroy((struct pw_proxy *)registry);
    pw_core_disconnect(core);
    pw_context_destroy(context);
    pw_main_loop_destroy(f.main);
    pw_deinit();
    return 0;
}
