// VoxShift preset mappings and optional baseline PCM bridge, not a new ABI.
// The frozen SDK owns native loading, setters, preparation and teardown.
#define main voxshift_existing_sdk_host_main
#include "host_sim.cpp"
#undef main
#include <array>
#include <cfenv>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <locale>

namespace {
std::uint32_t bits(float value) {
    std::uint32_t result=0;std::memcpy(&result,&value,sizeof(result));return result;
}
template<std::size_t N> void values(std::ostream& stream,const std::array<float,N>& data) {
    stream<<'[';for(std::size_t i=0;i<N;++i)stream<<(i?",":"")<<double(data[i]);stream<<']';
}
template<std::size_t N> void bitValues(std::ostream& stream,const std::array<float,N>& data) {
    stream<<'[';for(std::size_t i=0;i<N;++i)stream<<(i?",":"")<<bits(data[i]);stream<<']';
}
}

int main(int argc,char** argv) {
    try {
        if(argc!=5)throw std::invalid_argument("LIB PROFILE mapping|render METADATA required");
        const std::string profile=argv[2],mode=argv[3];
        if(profile!="factoryDrive15Mix55"&&profile!="wetDrive15Mix100")throw std::invalid_argument("Unknown declared profile");
        if(mode!="mapping"&&mode!="render")throw std::invalid_argument("Unknown mapping/PCM mode");
        if(std::fegetround()!=FE_TONEAREST)throw std::runtime_error("Caller RNE required");
        Report report;report.print=false;Plug plugin;plugin.path=argv[1];
        g.sampleRate=44100;g.blockSize=128;g.playing=true;
        if(!mpcLoad(plugin,report,44100.,128))throw std::runtime_error("Actual SDK load failed");
        if(plugin.e->numParams!=14||plugin.e->numPrograms!=7||plugin.e->uniqueID!=0x467a6852||
           plugin.e->numInputs!=2||plugin.e->numOutputs!=2)throw std::runtime_error("Current native14/seven-program identity required");
        // Select the actual factory program. Only the declared wet profile
        // changes Mix, through the SDK's existing physical-text setter.
        disp(plugin.e,effSetProgram,0,1);
        std::array<char,256> program{};disp(plugin.e,effGetProgramName,0,0,program.data());
        if(std::string(program.data())!="Deep House")throw std::runtime_error("Wrong actual factory preset");
        if(profile=="wetDrive15Mix100"&&disp(plugin.e,effString2Parameter,6,0,const_cast<char*>("100"))!=1)
            throw std::runtime_error("SDK Mix physical setter rejected100");
        mpcPrepare(plugin,44100.,128);
        if(plugin.e->initialDelay!=0)throw std::runtime_error("Actual rolling baseline must declare zero output queue");
        std::array<float,14> normalized{},plain{};
        for(int i=0;i<14;++i)normalized[std::size_t(i)]=getParam(plugin.e,i);
        // This is the documented SDK tool API, executed INSIDE the actual
        // compiled plugin: op3 writes get(i) as native Float, no display text.
        if(disp(plugin.e,effVendorSpecific,0x4D506373,3,plain.data())!=14)
            throw std::runtime_error("Actual SDK plain-Float query unavailable");
        const std::string description=sdkDescribe(plugin.e);
        if(description.empty())throw std::runtime_error("Actual parameter IDs/schema unavailable");
        if(description.find("\"name\":\"Deep House\",\"values\":[-3,-12,-3,0,0,15,55,0]")==std::string::npos)
            throw std::runtime_error("Actual authored factory values differ");
        // Do NOT assert that percent-range readback equals its integer
        // caption: e.g. normalize15 then multiply by100 may round one ULP.
        // The exact plugin-produced Float values/bits below are authoritative.
        if(plain[1]!=-12.f||plain[2]!=-3.f||plain[3]!=0.f||plain[4]!=0.f||
           plain[5]<0.f||plain[5]>100.f||plain[6]<0.f||plain[6]>100.f||plain[7]!=0.f)
            throw std::runtime_error("Actual factory/wet plain controls differ");
        for(float value:plain)if(!std::isfinite(value))throw std::runtime_error("Nonfinite actual plain control");
        std::vector<float> source,output;
        if(mode=="render") {
            std::array<float,4096> buffer{};
            while(const auto count=std::fread(buffer.data(),sizeof(float),buffer.size(),stdin))
                source.insert(source.end(),buffer.begin(),buffer.begin()+std::ptrdiff_t(count));
            if(std::ferror(stdin)||source.empty()||source.size()%256)throw std::runtime_error("Complete128-frame stereo Float transport required");
            for(float value:source)if(!std::isfinite(value))throw std::runtime_error("Nonfinite source");
            output.resize(source.size());std::array<std::array<float,128>,2> in{},out{};
            for(std::size_t start=0;start<source.size()/2;start+=128) {
                for(std::size_t offset=0;offset<128;++offset)for(std::size_t ch=0;ch<2;++ch)in[ch][offset]=source[2*(start+offset)+ch];
                float* inputs[]{in[0].data(),in[1].data()};float* outputs[]{out[0].data(),out[1].data()};
                plugin.e->processReplacing(plugin.e,inputs,outputs,128);g.samplePos+=128;
                for(std::size_t offset=0;offset<128;++offset)for(std::size_t ch=0;ch<2;++ch)output[2*(start+offset)+ch]=out[ch][offset];
            }
            for(float value:output)if(!std::isfinite(value))throw std::runtime_error("Nonfinite complete SDK PCM");
        }
        for(int i=0;i<8;++i)if(bits(getParam(plugin.e,i))!=bits(normalized[std::size_t(i)]))throw std::runtime_error("Sound control moved during SDK bridge");
        if(std::fegetround()!=FE_TONEAREST)throw std::runtime_error("SDK lifecycle changed caller rounding");
        mpcClose(plugin);
        std::ofstream meta(argv[4]);meta.imbue(std::locale::classic());meta<<std::setprecision(17);
        meta<<"{\"schema\":\"voxshift-exact-preset-sdk-mapping-v1\",\"profile\":\""<<profile<<"\",\"mode\":\""<<mode
            <<"\",\"rate\":44100,\"block\":128,\"frames\":"<<source.size()/2<<",\"latency_samples\":0,\"timed\":false,\"factory_program\":1"
            <<",\"normalized_Float14\":";values(meta,normalized);meta<<",\"normalized_uint32_bits14\":";bitValues(meta,normalized);
        meta<<",\"plain_Float14\":";values(meta,plain);meta<<",\"plain_uint32_bits14\":";bitValues(meta,plain);
        meta<<",\"actual_sdk_parameter_schema\":"<<description<<",\"outside_callback_RNE_preserved\":true"
            <<",\"engine_control_arithmetic_witness\":\"Require full actual SDK PCM equals standalone clean baseline under SAME FP and accepted normalized bits; plain readback alone is not a final gain/drive/mix witness\"}\n";
        meta.close();if(!meta)throw std::runtime_error("Cannot retain exact SDK mapping metadata");
        if(mode=="render"&&std::fwrite(output.data(),sizeof(float),output.size(),stdout)!=output.size())return 3;
        return 0;
    } catch(const std::exception& error) {std::fprintf(stderr,"preset-control59: %s\n",error.what());return 2;}
}
